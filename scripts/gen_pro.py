"""Write the KiCad project file (design rules, net classes) and the project fp-lib-table."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
from kicadlib import ROOT, uid

KDIR = os.path.join(ROOT, "kicad")

# PCBWay limits for 2 oz (70 um) finished outer copper, "normal process" column of
# https://www.pcbway.com/capabilities.html and the 1/2/3 oz table on
# https://www.pcbway.com/helpcenter/ordering_parameter_instruction/What_is_the_Min_Track_Spacing_for_1oz__2oz__3oz__Copper_weight_.html
#   track / space >= 7 / 8 mil (0.178 / 0.203 mm)       -> 0.20 / 0.21 mm here
#   annular ring: via >= 7 mil, component hole >= 12 mil  -> 0.18 mm vias, 0.305 mm PTH pads (DRU file)
#   hole to hole: via >= 11 mil, component hole >= 16 mil -> 0.30 mm, 0.41 mm (DRU file)
#   copper to board edge (CNC) >= 0.25 mm                 -> 0.30 mm
RULES = {
    "allow_blind_buried_vias": False,
    "allow_microvias": False,
    "max_error": 0.005,
    "min_clearance": 0.21,
    "min_connection": 0.2,
    "min_copper_edge_clearance": 0.3,
    "min_groove_width": 0.0,
    "min_hole_clearance": 0.25,
    "min_hole_to_hole": 0.3,
    "min_microvia_diameter": 0.2,
    "min_microvia_drill": 0.1,
    "min_resolved_spokes": 2,
    "min_silk_clearance": 0.0,
    "min_text_height": 0.8,
    "min_text_thickness": 0.08,
    "min_through_hole_diameter": 0.3,
    "min_track_width": 0.2,
    "min_via_annular_width": 0.18,
    "min_via_diameter": 0.7,
    "solder_mask_to_copper_clearance": 0.0,
    "use_height_for_length_calcs": True,
}

# Rules the board setup cannot express. Plated holes of 0.5 mm and up are component holes;
# smaller plated holes (the ESP32 exposed-pad vias) fall under the via rules above.
DRU = """(version 1)

(rule "PCBWay 2oz: component hole annular ring >= 12 mil"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && A.Hole_Size_X >= 0.5mm")
  (constraint annular_width (min 0.305mm)))

(rule "PCBWay 2oz: component hole to hole >= 16 mil"
  (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.Hole_Size_X >= 0.5mm && B.Hole_Size_X >= 0.5mm")
  (constraint hole_to_hole (min 0.41mm)))
"""


def netclass(name, width, clearance, via, priority):
    return {
        "bus_width": 12, "clearance": clearance, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
        "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
        "name": name, "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": priority,
        "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": width,
        "via_diameter": via[0], "via_drill": via[1], "wire_width": 6,
    }


def main():
    classes = [netclass("Default", 0.25, D.DEFAULT_CLEARANCE, (0.8, 0.4), 2147483647)]
    patterns = []
    for i, (name, nc) in enumerate(D.NETCLASS.items()):
        classes.append(netclass(name, nc["width"], nc["clearance"], nc["via"], i))
        for n in nc["nets"]:
            patterns.append({"netclass": name, "pattern": n})
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2,
                             "silk_line_width": 0.12, "silk_text_size_h": 1.0, "silk_text_size_v": 1.0,
                             "silk_text_thickness": 0.15, "zones": {"min_clearance": 0.3}},
                "diff_pair_dimensions": [],
                "drc_exclusions": [],
                "meta": {"version": 2},
                "rule_severities": {
                    "silk_over_copper": "warning",
                    "silk_overlap": "warning",
                    "silk_edge_clearance": "warning",
                    "lib_footprint_issues": "warning",
                    "lib_footprint_mismatch": "warning",
                    "footprint_symbol_mismatch": "warning",
                },
                "rules": RULES,
                "track_widths": [0.0, 0.25, 0.5, 0.8, 1.0, 2.0],
                "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.8, "drill": 0.4},
                                   {"diameter": 1.0, "drill": 0.5}],
                "zones_allow_external_fillets": False,
            },
            "ipc2581": {"dist": "", "distpn": "", "internal_id": "", "mfg": "", "mpn": ""},
            "layer_presets": [],
            "viewports": [],
        },
        "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": D.PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {
            "classes": classes,
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": patterns,
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[uid("root-sheet"), "Root"]],
        "text_variables": {},
    }
    os.makedirs(KDIR, exist_ok=True)
    with open(os.path.join(KDIR, D.PROJECT + ".kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2, sort_keys=True)
        f.write("\n")
    with open(os.path.join(KDIR, D.PROJECT + ".kicad_dru"), "w") as f:
        f.write(DRU)
    # Project library tables: the local 'lamp' library plus every stock library the design uses,
    # referenced through KiCad's own path variables so the project opens on any KiCad 10 install.
    fplibs = sorted({p["footprint"].split(":")[0] for p in D.PARTS} - {"lamp"})
    symlibs = sorted({p["symbol"].split(":")[0] for p in D.PARTS} | {"power"})
    with open(os.path.join(KDIR, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n  (version 7)\n')
        f.write('  (lib (name "lamp")(type "KiCad")(uri "${KIPRJMOD}/lib/lamp.pretty")'
                '(options "")(descr "Project-local footprints"))\n')
        for lib in fplibs:
            f.write('  (lib (name "%s")(type "KiCad")(uri "${KICAD10_FOOTPRINT_DIR}/%s.pretty")'
                    '(options "")(descr ""))\n' % (lib, lib))
        f.write(')\n')
    with open(os.path.join(KDIR, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table\n  (version 7)\n')
        for lib in symlibs:
            f.write('  (lib (name "%s")(type "KiCad")(uri "${KICAD10_SYMBOL_DIR}/%s.kicad_sym")'
                    '(options "")(descr ""))\n' % (lib, lib))
        f.write(')\n')
    print("wrote project file")


if __name__ == "__main__":
    main()
