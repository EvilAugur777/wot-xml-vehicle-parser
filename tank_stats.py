import os
import sys
import struct
import base64
import locale
import argparse
import xml.etree.ElementTree as ET

PACKED_SECTION_MAGIC = 0x62A14E45

TEXTS = {
    "ru": {
        "err_read": "Ошибка: не удалось прочитать файл танка.",
        "warn_comp": " [!] Папка components не найдена по пути: {path}",
        "tank": "ТАНК",
        "sec_fire": "ОГНЕВАЯ МОЩЬ",
        "uvn": "УВН:",
        "disp": "Разброс на 100 м:",
        "aim": "Время сведения:",
        "reload": "Перезарядка:",
        "clip": "Барабан/лента:",
        "clip_val": "{count} сн. (КД внутри: {intra} с)",
        "auto": "Автопушка:",
        "auto_val": "макс. очередь {max_s} сн. / задержка {delay} с",
        "stab": "Стабилизация:",
        "stab_val": "движ. {move} / пов. шасси {rot} / башня {tur} / выстрел {shot}",
        "shells": "Снаряды:",
        "shell_row": "    - {kind:<18} | Урон: {dmg:<5} | Пробитие (100/500м): {piercing:<11} | Скорость: {speed} м/с",
        "sec_surv": "ЖИВУЧЕСТЬ",
        "hp": "Прочность:",
        "hp_val": "{total} ед. (корпус {hull} + башня {turret})",
        "armor": "Бронирование (Л/Б/К):",
        "armor_val": "корпус {hull} мм | башня {turret} мм",
        "sec_mob": "МОБИЛЬНОСТЬ",
        "speed": "Макс. скорость:",
        "speed_unit": "км/ч",
        "power": "Мощность / Масса:",
        "power_val": "{power} л.с. / {weight:.2f} т ({ratio} л.с./т)",
        "hull_rot": "Поворот шасси:",
        "turret_rot": "Поворот башни:",
        "rot_unit": "град/с",
        "terrain": "Сопр. грунтам:",
        "sec_conc": "НЕЗАМЕТНОСТЬ И НАБЛЮДЕНИЕ",
        "invis_still": "Неподвижная машина:",
        "invis_move": "В движении:",
        "invis_shot": "(после выстрела: {val:.2f}%)",
        "vision": "Обзор:",
        "radio": "Дальность связи:",
        "sec_unit": "с",
        "m_unit": "м",
    },
    "en": {
        "err_read": "Error: failed to read the vehicle XML file.",
        "warn_comp": " [!] Components folder not found at: {path}",
        "tank": "VEHICLE",
        "sec_fire": "FIREPOWER",
        "uvn": "Gun depression/elev.:",
        "disp": "Dispersion at 100 m:",
        "aim": "Aiming time:",
        "reload": "Reload time:",
        "clip": "Magazine/clip:",
        "clip_val": "{count} shells (intra-clip: {intra} s)",
        "auto": "Autocannon:",
        "auto_val": "max burst {max_s} shells / delay {delay} s",
        "stab": "Dispersion factors:",
        "stab_val": "move {move} / traverse {rot} / turret {tur} / after shot {shot}",
        "shells": "Shells:",
        "shell_row": "    - {kind:<18} | Damage: {dmg:<5} | Pen (100/500m): {piercing:<11} | Velocity: {speed} m/s",
        "sec_surv": "SURVIVABILITY",
        "hp": "Hit points:",
        "hp_val": "{total} HP (hull {hull} + turret {turret})",
        "armor": "Armor (F/S/R):",
        "armor_val": "hull {hull} mm | turret {turret} mm",
        "sec_mob": "MOBILITY",
        "speed": "Top speed:",
        "speed_unit": "km/h",
        "power": "Power / Weight:",
        "power_val": "{power} hp / {weight:.2f} t ({ratio} hp/t)",
        "hull_rot": "Hull traverse:",
        "turret_rot": "Turret traverse:",
        "rot_unit": "deg/s",
        "terrain": "Terrain resistance:",
        "sec_conc": "CONCEALMENT & SPOTTING",
        "invis_still": "Stationary:",
        "invis_move": "Moving:",
        "invis_shot": "(after shot: {val:.2f}%)",
        "vision": "View range:",
        "radio": "Signal range:",
        "sec_unit": "s",
        "m_unit": "m",
    }
}

def read_string_table(data, offset):
    strings = []
    pos = offset
    while pos < len(data):
        end = data.find(b'\x00', pos)
        if end == -1:
            break
        if end == pos:
            pos += 1
            break
        strings.append(data[pos:end].decode('utf-8', errors='replace'))
        pos = end + 1
    return strings, pos

def parse_value(data, vtype, start, end):
    raw = data[start:end]
    length = len(raw)
    if vtype == 0:
        return ""
    elif vtype == 1:
        return raw.decode('utf-8', errors='replace')
    elif vtype == 2:
        if length == 0:
            return "0"
        elif length == 1:
            return str(struct.unpack('<b', raw)[0])
        elif length == 2:
            return str(struct.unpack('<h', raw)[0])
        elif length == 4:
            return str(struct.unpack('<i', raw)[0])
        elif length == 8:
            return str(struct.unpack('<q', raw)[0])
        return str(int.from_bytes(raw, 'little', signed=True))
    elif vtype == 3:
        if length == 0:
            return "0.0"
        count = length // 4
        if count * 4 == length:
            floats = struct.unpack(f'<{count}f', raw)
            return " ".join(f"{x:.6g}" for x in floats)
        return raw.hex()
    elif vtype == 4:
        return "true" if (length > 0 and raw[0] != 0) else "false"
    elif vtype == 5:
        return base64.b64encode(raw).decode('ascii')
    return raw.decode('utf-8', errors='replace')

def build_element(data, offset, strings, tag_name):
    safe_tag = tag_name.replace(":", "_")
    elem = ET.Element(safe_tag)
    if offset + 2 > len(data):
        return elem

    children_count = struct.unpack_from('<H', data, offset)[0]
    pos = offset + 2

    self_desc = struct.unpack_from('<I', data, pos)[0]
    pos += 4
    self_end = self_desc & 0x0FFFFFFF
    self_type = (self_desc >> 28) & 0xF

    children = []
    for _ in range(children_count):
        name_idx, child_desc = struct.unpack_from('<HI', data, pos)
        pos += 6
        c_end = child_desc & 0x0FFFFFFF
        c_type = (child_desc >> 28) & 0xF
        c_name = strings[name_idx] if name_idx < len(strings) else f"unknown_{name_idx}"
        children.append((c_name, c_type, c_end))

    data_start = pos
    self_val = parse_value(data, self_type, data_start, data_start + self_end)
    if self_val:
        elem.text = self_val
    cur_offset = data_start + self_end

    for c_name, c_type, c_end in children:
        c_next = data_start + c_end
        if c_type == 0:
            child_el = build_element(data, cur_offset, strings, c_name)
            elem.append(child_el)
        else:
            child_el = ET.SubElement(elem, c_name.replace(":", "_"))
            val = parse_value(data, c_type, cur_offset, c_next)
            if val:
                child_el.text = val
        cur_offset = c_next

    return elem

def load_bw_xml(filepath):
    if not os.path.isfile(filepath):
        return None
    with open(filepath, 'rb') as f:
        data = f.read()
    if len(data) < 6:
        return None
    magic = struct.unpack_from('<I', data, 0)[0]
    if magic != PACKED_SECTION_MAGIC:
        return ET.parse(filepath).getroot()
    strings, tree_offset = read_string_table(data, 5)
    return build_element(data, tree_offset, strings, os.path.basename(filepath))

def get_text(el, path, default="—"):
    if el is None:
        return default
    node = el.find(path)
    return node.text.strip() if (node is not None and node.text) else default
def find_component(comp_root, name):
    if comp_root is None or not name:
        return None
    node = comp_root.find(f"shared/{name}")
    return node if node is not None else comp_root.find(name)

def get_armor_mm(part_el):
    if part_el is None:
        return "—"
    primary = get_text(part_el, "primaryArmor", "").split()
    vals = [get_text(part_el, f"armor/{zone}", zone) for zone in primary]
    return " / ".join(vals) if vals else "—"

def detect_lang():
    try:
        sys_lang = locale.getlocale()[0] or locale.getdefaultlocale()[0] or ""
        if any(k in sys_lang.lower() for k in ("ru", "russian", "1251")):
            return "ru"
    except Exception:
        pass
    return "en"

def parse_tank(tank_path, lang="ru"):
    t = TEXTS.get(lang, TEXTS["en"])
    root = load_bw_xml(tank_path)
    if root is None:
        print(t["err_read"])
        return

    nation_dir = os.path.dirname(os.path.abspath(tank_path))
    comp_dir = os.path.join(nation_dir, "components")

    guns_root = load_bw_xml(os.path.join(comp_dir, "guns.xml"))
    shells_root = load_bw_xml(os.path.join(comp_dir, "shells.xml"))
    engines_root = load_bw_xml(os.path.join(comp_dir, "engines.xml"))
    radios_root = load_bw_xml(os.path.join(comp_dir, "radios.xml"))

    tank_name = os.path.splitext(os.path.basename(tank_path))[0]
    hull_hp = float(get_text(root, "hull/maxHealth", "0"))
    turrets = root.findall("turrets0/*")
    turret = turrets[-1] if turrets else None
    turret_hp = float(get_text(turret, "maxHealth", "0"))
    total_hp = int(hull_hp + turret_hp)

    hull_armor = get_armor_mm(root.find("hull"))
    turret_armor = get_armor_mm(turret)

    chassis_list = root.findall("chassis/*")
    chassis = chassis_list[-1] if chassis_list else None
    fwd_speed = get_text(root, "speedLimits/forward", get_text(chassis, "speedLimits/forward", "—"))
    bwd_speed = get_text(root, "speedLimits/backward", get_text(chassis, "speedLimits/backward", "—"))
    terrain = get_text(chassis, "terrainResistance", "—").replace(" ", " / ")
    hull_rot = get_text(chassis, "rotationSpeed")
    turret_rot = get_text(turret, "rotationSpeed")

    eng_nodes = root.findall("engines/*")
    eng_name = eng_nodes[-1].tag if eng_nodes else ""
    eng_shared = find_component(engines_root, eng_name)
    power = float(get_text(eng_shared, "power", "0"))

    hull_weight = float(get_text(root, "hull/weight", "0"))
    chassis_weight = float(get_text(chassis, "weight", "0"))
    turret_weight = float(get_text(turret, "weight", "0"))
    eng_weight = float(get_text(eng_shared, "weight", "0"))

    gun_nodes = turret.findall("guns/*") if turret is not None else []
    gun_node = gun_nodes[-1] if gun_nodes else None
    gun_name = gun_node.tag if gun_node is not None else ""
    gun_shared = find_component(guns_root, gun_name)

    min_pitch_raw = get_text(gun_node, "pitchLimits/minPitch", get_text(gun_shared, "pitchLimits/minPitch", ""))
    max_pitch_raw = get_text(gun_node, "pitchLimits/maxPitch", get_text(gun_shared, "pitchLimits/maxPitch", ""))

    def extract_deg(raw_str, invert=False):
        parts = [float(x) for x in raw_str.split()]
        vals = parts[1::2] if len(parts) >= 2 else parts
        if not vals:
            return "—"
        deg = max(abs(v) for v in vals)
        return f"-{deg:g}°" if invert else f"+{deg:g}°"

    uvn_down = extract_deg(max_pitch_raw, invert=True)
    uvn_up = extract_deg(min_pitch_raw, invert=False)

    aim_time = get_text(gun_node, "aimingTime", get_text(gun_shared, "aimingTime"))
    dispersion = get_text(gun_node, "shotDispersionRadius", get_text(gun_shared, "shotDispersionRadius"))
    reload_time = float(get_text(gun_node, "reloadTime", get_text(gun_shared, "reloadTime", "0")))

    disp_chassis_move = get_text(chassis, "shotDispersionFactors/vehicleMovement")
    disp_chassis_rot = get_text(chassis, "shotDispersionFactors/vehicleRotation")
    disp_turret_rot = get_text(gun_node, "shotDispersionFactors/turretRotation", get_text(gun_shared, "shotDispersionFactors/turretRotation"))
    disp_after_shot = get_text(gun_node, "shotDispersionFactors/afterShot", get_text(gun_shared, "shotDispersionFactors/afterShot"))

    clip_node = gun_node.find("clip") if gun_node is not None else None
    if clip_node is None and gun_shared is not None:
        clip_node = gun_shared.find("clip")
    clip_count = int(get_text(clip_node, "count", "1"))
    clip_rate = float(get_text(clip_node, "rate", "0"))
    intra_clip = round(60.0 / clip_rate, 2) if clip_rate > 0 else 0

    auto_node = gun_node.find("autoShoot") if gun_node is not None else None
    if auto_node is None and gun_shared is not None:
        auto_node = gun_shared.find("autoShoot")

    shots_parent = gun_node.find("shots") if (gun_node is not None and gun_node.find("shots") is not None) else (gun_shared.find("shots") if gun_shared is not None else None)
    shells_info = []
    if shots_parent is not None:
        for s_node in shots_parent:
            s_name = s_node.tag
            piercing = get_text(s_node, "piercingPower", "—").replace(" ", " / ")
            speed = get_text(s_node, "speed", "—")
            s_shared = find_component(shells_root, s_name)
            kind = get_text(s_shared, "kind", "—")
            dmg = get_text(s_shared, "damage/armor", "—")
            shells_info.append((s_name, kind, dmg, piercing, speed))

    invis_still = float(get_text(root, "invisibility/still", "0")) * 100
    invis_move = float(get_text(root, "invisibility/moving", "0")) * 100
    invis_shot = float(get_text(root, "invisibility/firePenalty", "0")) * 100
    vision = get_text(turret, "circularVisionRadius")

    radio_nodes = root.findall("radios/*")
    radio_name = radio_nodes[-1].tag if radio_nodes else ""
    radio_shared = find_component(radios_root, radio_name)
    radio_dist = get_text(radio_shared, "distance")

    gun_weight = float(get_text(gun_node, "weight", get_text(gun_shared, "weight", "0")))
    total_weight_t = (hull_weight + chassis_weight + turret_weight + eng_weight + gun_weight) / 1000.0
    hp_per_ton = round(power / total_weight_t, 2) if total_weight_t > 0 else 0

    print("==================================================")
    print(f" {t['tank']}: {tank_name}")
    print("==================================================")
    if guns_root is None:
        print(t["warn_comp"].format(path=comp_dir))
    print(f"\n[ {t['sec_fire']} ] ({gun_name})")
    print(f"  {t['uvn']:<22} {uvn_down} / {uvn_up}")
    print(f"  {t['disp']:<22} {dispersion}")
    print(f"  {t['aim']:<22} {aim_time} {t['sec_unit']}")
    print(f"  {t['reload']:<22} {reload_time} {t['sec_unit']}")
    if clip_count > 1:
        print(f"  {t['clip']:<22} " + t["clip_val"].format(count=clip_count, intra=intra_clip))
    if auto_node is not None:
        max_shots = get_text(auto_node, "maxShots")
        shot_delay = get_text(auto_node, "shotDelay")
        if max_shots != "—" or shot_delay != "—":
            print(f"  {t['auto']:<22} " + t["auto_val"].format(max_s=max_shots, delay=shot_delay))
    print(f"  {t['stab']:<22} " + t["stab_val"].format(move=disp_chassis_move, rot=disp_chassis_rot, tur=disp_turret_rot, shot=disp_after_shot))

    if shells_info:
        print(f"  {t['shells']}")
        for s_name, kind, dmg, piercing, speed in shells_info:
            print(t["shell_row"].format(kind=kind, dmg=dmg, piercing=piercing, speed=speed))

    print(f"\n[ {t['sec_surv']} ]")
    print(f"  {t['hp']:<22} " + t["hp_val"].format(total=total_hp, hull=int(hull_hp), turret=int(turret_hp)))
    print(f"  {t['armor']:<22} " + t["armor_val"].format(hull=hull_armor, turret=turret_armor))

    print(f"\n[ {t['sec_mob']} ]")
    print(f"  {t['speed']:<22} {fwd_speed} / {bwd_speed} {t['speed_unit']}")
    print(f"  {t['power']:<22} " + t["power_val"].format(power=int(power), weight=total_weight_t, ratio=hp_per_ton))
    print(f"  {t['hull_rot']:<22} {hull_rot} {t['rot_unit']}")
    print(f"  {t['turret_rot']:<22} {turret_rot} {t['rot_unit']}")
    print(f"  {t['terrain']:<22} {terrain}")

    print(f"\n[ {t['sec_conc']} ]")
    print(f"  {t['invis_still']:<22} {invis_still:.2f}% " + t["invis_shot"].format(val=invis_still * (invis_shot / 100)))
    print(f"  {t['invis_move']:<22} {invis_move:.2f}% " + t["invis_shot"].format(val=invis_move * (invis_shot / 100)))
    print(f"  {t['vision']:<22} {vision} {t['m_unit']}")
    print(f"  {t['radio']:<22} {radio_dist} {t['m_unit']}")
    print("==================================================")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="World of Tanks / Mir Tankov binary vehicle XML parser")
    parser.add_argument("xml_path", help="Path to vehicle XML file (e.g. scripts/item_defs/vehicles/germany/G20_Marder_II.xml)")
    parser.add_argument("--lang", choices=["ru", "en"], default=detect_lang(), help="Output language (ru / en, auto-detected by default)")
    args = parser.parse_args()
    parse_tank(args.xml_path, lang=args.lang)
