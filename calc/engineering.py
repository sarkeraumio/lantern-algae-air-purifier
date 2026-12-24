"""Lantern design numbers: CG + tip (empty/half/full, and vs a conventional tank-on-top layout),
tank stress, spine stiffness, airlift circulation, pump, airflow/CADR, noise, power, drain/refill, cartons."""
import json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
recs = json.loads((HERE.parent / "cad" / "mass_report.json").read_text(encoding="utf-8"))
g = 9.81
R_BORE, Z_APEX, Z_SEAT, RHO = 146.0, 100.0, 120.0, 1.02
FILL_L = round(sum(r["kg"] for r in recs if r["group"] == "water") / RHO, 1)
CASTORS = [(160 * math.sqrt(2), a) for a in (45, 135, 225, 315)]
SWIVEL = 22.0
dry = [r for r in recs if r["group"] == "dry"]
M_DRY = sum(r["kg"] for r in dry)
FILTER = sum(r["kg"] for r in recs if r["group"] == "filter")
CROWN_Z = 860


def culture(litres, a_rm=math.pi * (R_BORE / 10) ** 2 - math.pi * (8.0 ** 2 - 7.85 ** 2)):
    a = a_rm
    v_cone = math.pi * (R_BORE / 10) ** 2 * (Z_SEAT - Z_APEX) / 10 / 3 / 1000
    z_cone = Z_APEX + 0.75 * (Z_SEAT - Z_APEX)
    v_cyl = max(litres - v_cone, 0)
    h = v_cyl * 1000 / a * 10
    vol = v_cone + v_cyl
    return vol * RHO, (v_cone * z_cone + v_cyl * (Z_SEAT + h / 2)) / vol, Z_SEAT + h


def edge(pt, inset):
    poly = [((R - inset) * math.cos(math.radians(t)), (R - inset) * math.sin(math.radians(t))) for R, t in CASTORS]
    best = 1e9
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        ex, ey = x2 - x1, y2 - y1
        best = min(best, (ex * (pt[1] - y1) - ey * (pt[0] - x1)) / math.hypot(ex, ey))
    return best


def states(layout="lantern"):
    rows = []
    # dry parts with filter included in the CG (it is in the unit when used)
    parts = [r for r in recs if r["group"] in ("dry", "filter")]
    for st, frac in (("empty", 0), ("half", 0.5), ("full", 1)):
        mw, zw, top = culture(FILL_L * frac) if frac else (0, 0, None)
        sx = sy = sz = 0.0; m = 0.0
        for r in parts:
            x, y, z = r["com_mm"]
            if layout == "conventional":       # same parts, crown under the tank (tank-on-top arrangement)
                z = z - (CROWN_Z - 70) if z >= CROWN_Z else z + (1385 - CROWN_Z - 15)
            m += r["kg"]; sx += r["kg"] * x; sy += r["kg"] * y; sz += r["kg"] * z
        if layout == "conventional" and frac:
            zw += 1385 - CROWN_Z - 15
        m += mw; sz += mw * zw
        cg = (sx / m, sy / m, sz / m)
        d_w = edge(cg[:2], SWIVEL); d_n = edge(cg[:2], 0)
        rows.append(dict(layout=layout, state=st, culture_L=round(FILL_L * frac, 1), mass_kg=round(m, 1),
                         cg_x=round(cg[0], 1), cg_y=round(cg[1], 1), cg_z=round(cg[2]),
                         tip_nominal=round(math.degrees(math.atan2(d_n, cg[2])), 1),
                         tip_worst=round(math.degrees(math.atan2(d_w, cg[2])), 1),
                         edge_worst=round(d_w), water_top=round(top) if top else None))
    return rows


R = {}
R["mass"] = {"dry_kg": round(M_DRY, 2), "filter_kg": FILTER, "culture_L": FILL_L, "height_mm": 1385, "footprint": "400 x 400"}
R["tip"] = states("lantern")
R["tip_conventional"] = states("conventional")

# tank wall
depth = (730 - Z_APEX) / 1000
p = 1050 * g * depth
R["hoop"] = {"depth_m": depth, "p_kPa": round(p / 1000, 2), "sigma_MPa": round(p * 0.148 / 0.004 / 1e6, 3),
             "PMMA_long_term_design_MPa": 5.0, "SF": round(5.0 / (p * 0.148 / 0.004 / 1e6))}

# spine: C 50 x 20 x 3, 6063-T6, cantilever from plinth, crown on top
b, h, t = 50.0, 25.0, 3.0  # mm (b along x, h along y)
A = b * t + 2 * (h - t) * t
yc = (b * t * t / 2 + 2 * (h - t) * t * (t + (h - t) / 2)) / A
I_y = (b * t ** 3 / 12 + b * t * (yc - t / 2) ** 2 + 2 * (t * (h - t) ** 3 / 12 + (h - t) * t * (t + (h - t) / 2 - yc) ** 2))
I_x = (t * b ** 3 / 12 + 2 * ((h - t) * t ** 3 / 12 + (h - t) * t * (b / 2 - t / 2) ** 2))
I_min = 2 * min(I_x, I_y)   # two spines, push in the weak direction
L = CROWN_Z - 55
m_crown = sum(r["kg"] for r in recs if r["group"] in ("dry", "filter") and r["com_mm"][2] >= CROWN_Z)
full = [r for r in R["tip"] if r["state"] == "full"][0]
F_tip = full["mass_kg"] * g * full["edge_worst"] / 1000 / (1385 / 1000)   # push at the top that would tip it
M_base = F_tip * (1385 - 55) / 1000 + m_crown * g * 0.178
c = max(yc, h - yc)
sig = M_base * 1000 * c / I_min
E = 69000.0
defl_100N = 100 * (L ** 3) / (3 * E * I_min)
R["spine"] = {"section": "2 x C 50x25x3 6063-T6 at 250/290 deg", "I_min_mm4": round(I_min), "crown_kg": round(m_crown, 2),
              "F_to_tip_full_N": round(F_tip), "M_base_Nm": round(M_base, 1), "sigma_MPa": round(sig, 1),
              "yield_MPa": 160, "SF": round(160 / sig, 1), "crown_deflection_100N_mm": round(defl_100N, 1),
              "single_spine_note": "first iteration with ONE C50x20x3 gave SF 1.1 and 29 mm deflection -> rejected"}

# pump + airlift circulation (Chisti 1989 internal-loop energy balance)
h_sub = (730 - 116) / 1000
need = 1050 * g * h_sub / 1000 + 3.0 + 1.5
Q = 8.0 / 60000  # m3/s
A_r = math.pi * 0.0785 ** 2
A_d = math.pi * (0.146 ** 2 - 0.080 ** 2)
A_b = math.pi * 0.160 * 0.035
U_gr = Q / A_r
eps_r = U_gr / (0.24 + 1.35 * (U_gr + 0.2) ** 0.93)
K_B = 11.402 * (A_d / A_b) ** 0.789
h_D = (690 - 150) / 1000
U_lr = math.sqrt(2 * g * h_D * eps_r / (1 / (1 - eps_r) ** 2 + K_B * (A_r / A_d) ** 2))
Q_l = U_lr * A_r
R["aeration"] = {"submergence_m": h_sub, "need_kPa_rho1050": round(need, 1), "spec_kPa": 20, "margin": round(20 / need, 2),
                 "air_L_min": 8, "vvm": round(8 / FILL_L, 2), "U_gas_riser_mm_s": round(U_gr * 1000, 1),
                 "gas_holdup_riser": round(eps_r, 3), "K_bottom": round(K_B, 1),
                 "liquid_up_m_s": round(U_lr, 2), "liquid_down_m_s": round(Q_l / A_d, 3),
                 "bottom_gap_m_s": round(Q_l / A_b, 2), "loop_time_s": round(FILL_L / 1000 / Q_l, 1),
                 "spirulina_settling_mm_s": "0.1-1 (filaments, worst case aggregates)",
                 "margin_vs_settling": round(Q_l / A_d * 1000 / 1.0)}

# air path
A_f = math.pi * 0.200 * 0.290
R["air"] = {"filter": "Xiaomi Mi 2/3/Pro compatible, Ø200 x 290", "filter_face_m2": round(A_f, 3),
            "flow_max_m3h": 330, "face_vel_max_m_s": round(330 / 3600 / A_f, 2), "dp_filter_max_Pa": 140,
            "fan": "Ø190 backward-curved EC, 24 V, ~2,100 rpm max", "single_pass_eff": 0.9,
            "CADR_max_m3h": round(330 * 0.9), "flow_low_m3h": 90, "CADR_low_m3h": 81,
            "inlet_slot_area_m2": round(60 * 0.006 * 0.262, 3), "inlet_vel_max_m_s": round(330 / 3600 / (60 * 0.006 * 0.262), 1),
            "outlet": "vertical, top, 36 radial slots -> throws clean air to ceiling; inlet 0.94-1.24 m horizontal: no short-circuit"}
R["air"]["inlet_note"] = "inlet slot velocity >3 m/s at max is noisy -> production grille = perforated 2 mm holes 40% open (0.1 m2, 0.9 m/s)"

# noise: fan scales ~50 log(Q ratio) from Xiaomi 3H ref (64 dB(A) at 380 m3/h)
fan = lambda q: 64 - 50 * math.log10(380 / q)
liner = 2.0
src_low = {"fan_90m3h": round(fan(90) - liner, 1), "pump_in_box": 40 - 12, "bubbles_draft_tube": 26}
tot = lambda d: round(10 * math.log10(sum(10 ** (v / 10) for v in d.values())), 1)
src_max = {"fan_330m3h": round(fan(330) - liner, 1), "pump_in_box": 28, "bubbles": 26}
R["noise_dBA_1m"] = {"low_sources": src_low, "low_total": tot(src_low),
                     "fan_off_total": tot({"p": 28, "b": 26}), "max_sources": src_max, "max_total": tot(src_max)}

# power
loads = {"fan 24 V EC max": 30, "air pump 24 V": 10, "LED 4 x 0.7 m x 10 W/m": 28, "display + SEN66 + MCU": 4}
R["power"] = {"loads_W": loads, "total_W": sum(loads.values()), "brick": "Mean Well GST90A24 (90 W, 24 V 3.75 A)",
              "margin": round(90 / sum(loads.values()), 2)}

# drain / refill with the in-box reversible 24 V impeller pump (12 L/min), plus gravity option
R["drain_refill"] = {"connect_min": 0.5, "pump_out_min": round(FILL_L / 12, 1), "rinse_min": 1.5,
                     "refill_min": round(FILL_L / 12, 1), "close_min": 0.5}
R["drain_refill"]["total_min"] = round(sum(v for k, v in R["drain_refill"].items() if k.endswith("_min")), 1)

# cartons (divisor 5000)
cartons = [("C1 tank kit: tube, cup, draft tube, lid, 2 spines, shroud, LED bars", 360, 360, 880, 9.4),
           ("C2 crown kit: crown (assembled, filter inside), plinth + castors, brick, drain kit", 420, 420, 650, 9.8)]
cr = []
for name, l, w, hh, kg in cartons:
    vol = l * w * hh / 5e6
    cr.append({"carton": name, "dims_mm": f"{l} x {w} x {hh}", "gross_kg": kg, "vol_kg": round(vol, 1), "chargeable_kg": round(max(vol, kg), 1)})
R["cartons"] = cr
R["chargeable_per_unit_kg"] = round(sum(c["chargeable_kg"] for c in cr), 1)
R["actual_per_unit_kg"] = round(sum(c["gross_kg"] for c in cr), 1)

(HERE / "engineering_results.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
print(json.dumps({k: R[k] for k in ("mass", "tip", "spine", "aeration", "noise_dBA_1m", "drain_refill")}, indent=1))
for r in R["tip_conventional"]:
    print("conventional", r["state"], r["cg_z"], r["tip_worst"])
print("chargeable kg/unit", R["chargeable_per_unit_kg"])
