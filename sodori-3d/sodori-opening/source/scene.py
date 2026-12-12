# SPDX-License-Identifier: MIT
# Commercial-grade autumn miniature shop opening ("부동산 소도리") on a gold plinth:
# - Olive-green wooden storefront inspired by the user's reference photo
# - Glowing 3D gold sign ("부동산 소도리") & side blade sign ("소도리")
# - Sunlit reflective silver road, classic streetlamp, parked car
# - Queue of 5 stylized miniature people waiting outside the shop door
# - Lush green grass park & trees in the background under a clear autumn sky
# - Two animated birds flying across the sky at staggered times with flapping wings
# Adapted from CONNECT AI LAB's 02-night-shop (MIT), originally inspired by
# JiaYang-BUAA/blender-code-dioramas (MIT): no code or files copied from it.
import os
import glob
import math
import bpy

from cab import make as M


def _find_ko_font():
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "C:/Windows/Fonts/malgunbd.ttf",
        "C:/Windows/Fonts/malgun.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    found = glob.glob("/usr/share/fonts/**/*Noto*CJK*.ttc", recursive=True)
    return found[0] if found else candidates[0]


KO_FONT = _find_ko_font()


def _add_sphere(name, radius, loc, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def _build_stylized_tree(name, x, y, z, scale, trunk_mat, foliage_mats, r):
    h_trunk = 1.35 * scale
    M.cyl(f"{name}_trunk", 0.08 * scale, h_trunk, (x, y, z + h_trunk / 2), trunk_mat)
    # Multi-cluster lush canopy
    offsets = [
        (0.0, 0.0, h_trunk + 0.45 * scale, 0.56 * scale),
        (0.32 * scale, -0.18 * scale, h_trunk + 0.28 * scale, 0.42 * scale),
        (-0.30 * scale, 0.16 * scale, h_trunk + 0.34 * scale, 0.44 * scale),
        (0.10 * scale, 0.28 * scale, h_trunk + 0.68 * scale, 0.38 * scale),
    ]
    for idx, (dx, dy, dz, rad) in enumerate(offsets):
        mat = foliage_mats[idx % len(foliage_mats)]
        _add_sphere(f"{name}_leaf_{idx}", rad, (x + dx, y + dy, z + dz), mat, scale=(1.05, 1.0, 0.92))


def _build_waiting_person(idx, x, y, z, yaw_deg, coat_mat, pants_mat, skin_mat, hair_mat, bag_mat, total_frames):
    # Root empty for subtle idle sway animation
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x, y, z))
    root = bpy.context.active_object
    root.name = f"person_{idx}_root"
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    parts = []
    # Shoes & legs
    for sx in (-0.055, 0.055):
        leg = M.cyl(f"p{idx}_leg_{sx}", 0.042, 0.34, (x + sx, y, z + 0.17), pants_mat)
        parts.append(leg)
    # Coat / torso
    torso = M.cyl(f"p{idx}_torso", 0.105, 0.38, (x, y, z + 0.50), coat_mat)
    parts.append(torso)
    # Shoulders rounded cap
    sh = _add_sphere(f"p{idx}_sh", 0.115, (x, y, z + 0.68), coat_mat, scale=(1.15, 0.85, 0.65))
    parts.append(sh)
    # Head
    head = _add_sphere(f"p{idx}_head", 0.095, (x, y, z + 0.84), skin_mat)
    parts.append(head)
    # Hair cap
    hair = _add_sphere(f"p{idx}_hair", 0.102, (x, y - 0.015, z + 0.87), hair_mat, scale=(1.02, 1.04, 0.85))
    parts.append(hair)
    # Small handbag / tote on alternate people
    if idx % 2 == 0:
        bag = M.box(f"p{idx}_bag", (0.06, 0.14, 0.16), (x + 0.13, y, z + 0.42), bag_mat, bevel=0.015)
        parts.append(bag)

    # Parent all parts to root
    for p in parts:
        p.parent = root
        p.matrix_parent_inverse = root.matrix_world.inverted()

    # Subtle living idle sway (staggered by person index)
    base_z = math.radians(yaw_deg)
    phase = idx * 9
    for f in range(1, total_frames + 1, 24):
        sway = math.radians(3.5) * math.sin((f + phase) * 0.14)
        root.rotation_euler = (0.0, sway * 0.35, base_z + sway)
        root.keyframe_insert(data_path="rotation_euler", frame=f)
    root.rotation_euler = (0.0, 0.0, base_z)
    root.keyframe_insert(data_path="rotation_euler", frame=total_frames)
    return root


def _build_flying_bird(name, start_pos, mid_pos, end_pos, start_frame, end_frame, body_mat, tip_mat, scale=1.0):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=start_pos)
    bird = bpy.context.active_object
    bird.name = name

    # Compute flight heading
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    heading = math.atan2(dy, dx)

    # Sleek bird body along +X
    body = _add_sphere(f"{name}_body", 0.085 * scale, start_pos, body_mat, scale=(2.3, 0.72, 0.68))
    body.parent = bird
    body.matrix_parent_inverse = bird.matrix_world.inverted()

    # Tail fan
    tail = M.box(
        f"{name}_tail",
        (0.14 * scale, 0.12 * scale, 0.018 * scale),
        (start_pos[0] - 0.21 * scale, start_pos[1], start_pos[2] + 0.01 * scale),
        tip_mat,
        bevel=0.005,
    )
    tail.parent = bird
    tail.matrix_parent_inverse = bird.matrix_world.inverted()

    # Left & right articulated wings pivoted at shoulders
    wings = []
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        bpy.ops.object.empty_add(
            type="PLAIN_AXES",
            location=(start_pos[0] + 0.02 * scale, start_pos[1] + sgn * 0.04 * scale, start_pos[2] + 0.02 * scale),
        )
        wpiv = bpy.context.active_object
        wpiv.name = f"{name}_wing_{side}_piv"
        wpiv.parent = bird
        wpiv.matrix_parent_inverse = bird.matrix_world.inverted()

        w_inner = M.box(
            f"{name}_wing_{side}_in",
            (0.16 * scale, 0.30 * scale, 0.022 * scale),
            (
                start_pos[0] + 0.01 * scale,
                start_pos[1] + sgn * 0.19 * scale,
                start_pos[2] + 0.02 * scale,
            ),
            body_mat,
            bevel=0.008,
        )
        w_tip = M.box(
            f"{name}_wing_{side}_tip",
            (0.11 * scale, 0.20 * scale, 0.016 * scale),
            (
                start_pos[0] - 0.03 * scale,
                start_pos[1] + sgn * 0.42 * scale,
                start_pos[2] + 0.02 * scale,
            ),
            tip_mat,
            bevel=0.006,
        )
        for w in (w_inner, w_tip):
            w.parent = wpiv
            w.matrix_parent_inverse = wpiv.matrix_world.inverted()
        wings.append((wpiv, sgn))

    # Animate staggered flight path (graceful arc)
    bird.rotation_euler = (0.0, math.radians(-5.0), heading)
    bird.location = start_pos
    bird.keyframe_insert(data_path="location", frame=max(1, start_frame))
    bird.keyframe_insert(data_path="rotation_euler", frame=max(1, start_frame))

    mid_f = int((start_frame + end_frame) / 2)
    bird.location = mid_pos
    bird.rotation_euler = (math.radians(6.0), math.radians(-2.0), heading + math.radians(4.0))
    bird.keyframe_insert(data_path="location", frame=mid_f)
    bird.keyframe_insert(data_path="rotation_euler", frame=mid_f)

    bird.location = end_pos
    bird.rotation_euler = (0.0, math.radians(3.0), heading - math.radians(3.0))
    bird.keyframe_insert(data_path="location", frame=end_frame)
    bird.keyframe_insert(data_path="rotation_euler", frame=end_frame)

    # Animate smooth flapping wings throughout flight
    flap_period = 10
    for f in range(max(1, start_frame), end_frame + 1, flap_period // 2):
        up = ((f - start_frame) // (flap_period // 2)) % 2 == 0
        angle = math.radians(34.0 if up else -24.0)
        for wpiv, sgn in wings:
            wpiv.rotation_euler = (sgn * angle, 0.0, 0.0)
            wpiv.keyframe_insert(data_path="rotation_euler", frame=f)

    return bird


def build(ctx, sign="부동산 소도리", sub="JEJU REAL ESTATE · 소도리", blade="소도리", seed=7):
    r = M.rng(seed)
    made = {}
    total_frames = max(36, int(getattr(ctx, "frames", 0) or bpy.context.scene.frame_end or 144))

    # --- Commercial-grade materials --------------------------------------------------------------------------------
    gold = M.mat("gold_emit", "#FFB824", rough=0.16, metal=1.0, emit="#FFA818", power=2.8)
    gold_plinth = M.mat("gold_plinth", "#D4A43C", rough=0.20, metal=0.96, coat=0.6)
    gold_trim = M.mat("gold_trim", "#F5CB5C", rough=0.14, metal=1.0, coat=0.5)
    ivory_emit = M.mat("ivory_emit", "#FFF8E7", rough=0.32, emit="#FFF1D0", power=2.0)

    # Sunlit reflective silver road
    silver_road = M.rough_noise(
        M.mat("silver_road", "#CFD7E2", rough=0.11, metal=0.78, coat=1.0),
        lo=0.04,
        hi=0.18,
        scale=3.8,
    )
    sun_glint = M.mat("sun_glint", "#E8EEF7", rough=0.025, metal=0.94, coat=1.0)
    paving = M.rough_noise(M.mat("paving", "#CEC7BC", rough=0.40, coat=0.18), lo=0.20, hi=0.55, scale=8.5)
    curb = M.mat("curb", "#E0DAD0", rough=0.45)

    # Olive-green wooden storefront (matching attached reference image)
    olive_wood = M.rough_noise(M.mat("olive_wood", "#536B33", rough=0.48, coat=0.18), lo=0.35, hi=0.62, scale=12.0)
    olive_dark = M.mat("olive_dark", "#3A4D22", rough=0.52)
    cream_wall = M.mat("cream_wall", "#F2EFE8", rough=0.58)
    upper_blue = M.mat("upper_blue", "#BACAD9", rough=0.62)
    beige_siding = M.mat("beige_siding", "#D9CFC3", rough=0.64)
    wood_brown = M.mat("wood_brown", "#5E3F24", rough=0.48)
    fascia_wood = M.mat("fascia_wood", "#261E16", rough=0.32, coat=0.45)

    glass = M.mat("glass", "#DCECF8", rough=0.015, transmission=0.96, ior=1.45, alpha=1.0)
    interior = M.mat("interior", "#FFE8C8", rough=0.50, emit="#FFDBA8", power=2.8)
    win_warm = M.mat("win_warm", "#FFE2B2", rough=0.42, emit="#FFD08A", power=1.7)
    win_sky = M.mat("win_sky", "#7EA4CC", rough=0.05, coat=1.0)

    lamp_glow = M.mat("lamp_glow", "#FFE2A8", emit="#FFD27D", power=15.0)
    metal = M.mat("metal", "#282B30", rough=0.28, metal=0.90)
    car_paint = M.mat("car_paint", "#B83B2A", rough=0.14, metal=0.58, coat=1.0)
    tyre = M.mat("tyre", "#101012", rough=0.80)
    tail = M.mat("tail", "#D92B1C", rough=0.18, coat=0.85)
    head = M.mat("head", "#FFF7E6", emit="#FFF2D6", power=4.5)
    line = M.mat("line", "#FFFFFF", rough=0.32)

    # Lush grass & park trees palette
    grass_lush = M.rough_noise(M.mat("grass_lush", "#4B8B3B", rough=0.72), lo=0.55, hi=0.88, scale=14.0)
    grass_hill = M.rough_noise(M.mat("grass_hill", "#599B44", rough=0.78), lo=0.60, hi=0.92, scale=9.0)
    leaf_green = M.mat("leaf_green", "#3F7830", rough=0.58)
    leaf_bright = M.mat("leaf_bright", "#62A442", rough=0.58)
    leaf_gold = M.mat("leaf_gold", "#E49428", rough=0.55)
    leaf_red = M.mat("leaf_red", "#CF4E26", rough=0.55)
    flower_white = M.mat("flower_white", "#FAF4E4", rough=0.52)

    # People & birds palette
    skin_mat = M.mat("skin", "#F2C7A5", rough=0.55)
    hair_dark = M.mat("hair_dark", "#241C18", rough=0.65)
    hair_brown = M.mat("hair_brown", "#5A3825", rough=0.62)
    pants_dark = M.mat("pants_dark", "#242B38", rough=0.72)
    pants_beige = M.mat("pants_beige", "#B8A58B", rough=0.72)
    bag_leather = M.mat("bag_leather", "#6E3B1E", rough=0.42, coat=0.25)
    coats = [
        M.mat("coat_navy", "#223A5E", rough=0.65),
        M.mat("coat_camel", "#C6955A", rough=0.65),
        M.mat("coat_cream", "#EDE5D5", rough=0.65),
        M.mat("coat_burgundy", "#7D2935", rough=0.65),
        M.mat("coat_olive", "#465D3A", rough=0.65),
    ]
    bird_white = M.mat("bird_white", "#FAF8F2", rough=0.35, coat=0.2)
    bird_tip = M.mat("bird_tip", "#3A4654", rough=0.45)

    W, D = 7.2, 5.0  # plinth footprint

    # --- gold plinth: brushed metallic gold stand with bright champagne rim ----------------------------------------
    made["plinth"] = M.box("plinth", (W + 0.36, D + 0.36, 0.62), (0, 0, -0.33), gold_plinth, bevel=0.04)
    M.box("gold_rim_top", (W + 0.42, D + 0.42, 0.045), (0, 0, -0.025), gold_trim, bevel=0.01)
    M.box("gold_rim_bot", (W + 0.44, D + 0.44, 0.045), (0, 0, -0.615), gold_trim, bevel=0.01)

    # --- background lush green grass lawn, rolling park hills & trees (outside camera target) ----------------------
    # Expansive lush green lawn extending cleanly to the horizon (no visible square edge)
    M.box("park_lawn", (180.0, 180.0, 0.4), (0.0, 25.0, -0.84), grass_lush)
    # Soft rolling green hills in the distance
    _add_sphere("hill_left", 9.0, (-9.5, 13.5, -5.8), grass_hill, scale=(1.7, 1.1, 0.62))
    _add_sphere("hill_mid", 11.0, (1.5, 17.0, -7.2), grass_lush, scale=(1.9, 1.1, 0.60))
    _add_sphere("hill_right", 10.0, (11.5, 14.0, -6.4), grass_hill, scale=(1.7, 1.1, 0.64))

    # Background park trees (green + autumn accents balanced on both sides)
    bg_trees = [
        ("bg_t1", -5.8, 3.6, -0.64, 1.25, [leaf_green, leaf_bright, leaf_green]),
        ("bg_t2", -4.4, 5.8, -0.64, 1.55, [leaf_bright, leaf_gold, leaf_green]),
        ("bg_t3", -1.6, 7.2, -0.64, 1.70, [leaf_green, leaf_bright, leaf_green]),
        ("bg_t4", 2.4, 7.6, -0.64, 1.60, [leaf_gold, leaf_green, leaf_bright]),
        ("bg_t5", 5.2, 4.8, -0.64, 1.45, [leaf_green, leaf_red, leaf_gold]),
        ("bg_t6", 6.4, 2.2, -0.64, 1.20, [leaf_bright, leaf_green, leaf_green]),
        ("bg_t7", -7.2, 1.2, -0.64, 1.15, [leaf_green, leaf_gold, leaf_bright]),
        ("bg_t8", 4.2, 9.8, -0.64, 1.90, [leaf_green, leaf_bright, leaf_green]),
        ("bg_t9", -3.2, 10.2, -0.64, 1.85, [leaf_bright, leaf_green, leaf_gold]),
        ("bg_t10", 7.8, 6.4, -0.64, 1.65, [leaf_green, leaf_bright, leaf_gold]),
        ("bg_t11", 8.8, 1.5, -0.64, 1.30, [leaf_green, leaf_gold, leaf_green]),
    ]
    for tname, tx, ty, tz, sc, mats in bg_trees:
        _build_stylized_tree(tname, tx, ty, tz, sc, wood_brown, mats, r)

    # --- sunlit reflective silver road + sidewalk ------------------------------------------------------------------
    M.box("street", (W, 2.3, 0.04), (0, -D / 2 + 1.15, 0.0), silver_road)
    for i in range(7):
        M.box(f"dash{i}", (0.45, 0.07, 0.006), (-W / 2 + 0.6 + i * 1.0, -1.45, 0.022), line)
    for (x, y, rx, ry) in [(-1.5, -1.05, 0.85, 0.30), (1.3, -1.75, 0.65, 0.24), (2.5, -0.95, 0.45, 0.18)]:
        M.disc(f"glint{x}", rx, ry, (x, y, 0.023), sun_glint)

    M.box("sidewalk", (W, 0.9, 0.12), (0, -D / 2 + 2.3 + 0.45, 0.04), paving)
    M.box("curb", (W, 0.1, 0.14), (0, -D / 2 + 2.32, 0.05), curb)
    yb = -D / 2 + 3.2  # building front line (0.70)
    M.box("lot", (W, D - 3.2, 0.12), (0, yb + (D - 3.2) / 2, 0.04), paving)

    # --- the shop: olive-green wooden storefront ("부동산 소도리") -------------------------------------------------
    sx0, sx1, h1 = -1.9, 1.6, 2.95
    sw = sx1 - sx0
    cx = (sx0 + sx1) / 2
    depth = 1.65

    M.box("shop_back", (sw, 0.12, h1), (cx, yb + depth, h1 / 2 + 0.1), olive_wood)
    M.box("shop_side_l", (0.16, depth, h1), (sx0, yb + depth / 2, h1 / 2 + 0.1), olive_wood)
    M.box("shop_side_r", (0.16, depth, h1), (sx1, yb + depth / 2, h1 / 2 + 0.1), olive_wood)
    M.box("shop_floor", (sw, depth, 0.05), (cx, yb + depth / 2, 0.12), M.mat("floor_in", "#D9C7AE", rough=0.30, coat=0.35))
    M.box("shop_ceiling", (sw, depth, 0.12), (cx, yb + depth / 2, h1 + 0.1), olive_dark)
    M.box("interior_glow", (sw - 0.3, 0.02, h1 - 0.55), (cx, yb + depth - 0.08, h1 / 2 + 0.22), interior)
    M.box("ceiling_panel", (sw - 0.5, depth - 0.5, 0.02), (cx, yb + depth / 2, h1 + 0.03), M.mat("panel", "#FFFFFF", emit="#FFF3DC", power=4.5))

    # Horizontal olive-green wooden clapboard slats
    for k in range(4):
        M.box(f"slat{k}", (sw + 0.08, 0.08, 0.16), (cx, yb - 0.02, h1 - 0.08 - k * 0.18), olive_wood, bevel=0.008)
    M.box("wainscot", (sw * 0.64, 0.10, 0.68), (cx + 0.48, yb - 0.01, 0.44), olive_wood, bevel=0.01)

    # Interior real estate property cards & warm consultation desk
    M.box("desk", (1.25, 0.48, 0.88), (cx + 0.45, yb + 0.62, 0.56), wood_brown)
    M.box("desk_top", (1.30, 0.52, 0.04), (cx + 0.45, yb + 0.62, 1.02), gold_trim)
    for k in range(6):
        M.box(f"card{k}", (0.24, 0.02, 0.32), (cx - 0.25 + k * 0.30, yb + 0.18, 1.55), ivory_emit)

    # Left wooden door + large right display window
    door_x = sx0 + 0.56
    M.box("door_frame_l", (0.10, 0.12, 2.15), (sx0 + 0.10, yb, 1.18), olive_dark)
    M.box("door_frame_r", (0.10, 0.12, 2.15), (sx0 + 1.02, yb, 1.18), olive_dark)
    M.box("door_panel", (0.82, 0.06, 2.05), (door_x, yb + 0.08, 1.12), olive_dark)
    M.box("door_glass", (0.52, 0.02, 1.25), (door_x, yb + 0.06, 1.32), glass)
    M.box("door_handle", (0.04, 0.08, 0.18), (door_x + 0.30, yb + 0.02, 1.05), gold_trim)

    win_cx = cx + 0.48
    win_w = sw * 0.60
    M.box("glass_front", (win_w, 0.02, 1.48), (win_cx, yb + 0.02, 1.52), glass)
    M.box("win_frame_r", (0.12, 0.12, 2.15), (sx1 - 0.06, yb, 1.18), olive_dark)
    M.box("win_sill", (win_w + 0.16, 0.16, 0.08), (win_cx, yb - 0.04, 0.78), wood_brown)

    # Wooden window flower box + greenery & blooms
    M.box("flower_box", (win_w * 0.88, 0.22, 0.22), (win_cx, yb - 0.14, 0.88), wood_brown, bevel=0.01)
    for k in range(7):
        fx = win_cx - win_w * 0.36 + k * (win_w * 0.12)
        M.box(f"foliage{k}", (0.18, 0.18, r.uniform(0.16, 0.26)), (fx, yb - 0.15, 1.06), leaf_green if k % 2 == 0 else leaf_gold, bevel=0.05)
        if k % 2 == 1:
            M.box(f"bloom{k}", (0.09, 0.09, 0.09), (fx, yb - 0.20, 1.18), flower_white, bevel=0.03)

    # Warm vintage wall lantern sconce
    M.box("sconce_mount", (0.08, 0.14, 0.22), (sx1 - 0.08, yb - 0.10, 1.72), metal)
    M.box("sconce_bulb", (0.09, 0.09, 0.14), (sx1 - 0.08, yb - 0.18, 1.68), lamp_glow)
    M.point("sconce_light", (sx1 - 0.08, yb - 0.28, 1.66), 24, "#FFD68A", 0.15, glossy=False)

    # Outdoor round bistro table & chairs
    tx, ty = win_cx - 0.05, yb - 0.56
    M.cyl("bistro_top", 0.26, 0.04, (tx, ty, 0.62), wood_brown)
    M.cyl("bistro_leg", 0.035, 0.56, (tx, ty, 0.32), metal)
    M.cyl("bistro_base", 0.17, 0.03, (tx, ty, 0.11), metal)
    for side in (-0.38, 0.38):
        M.box(f"chair_seat{side}", (0.25, 0.24, 0.04), (tx + side, ty + 0.08, 0.44), wood_brown)
        M.box(f"chair_back{side}", (0.25, 0.04, 0.34), (tx + side, ty + 0.19, 0.60), wood_brown)
        M.box(f"chair_leg{side}", (0.22, 0.20, 0.34), (tx + side, ty + 0.08, 0.25), metal)

    # Glowing gold shop sign board ("부동산 소도리")
    M.box("fascia", (sw + 0.24, 0.28, 0.80), (cx, yb - 0.10, h1 - 0.10 + 0.1), fascia_wood, bevel=0.018)
    M.box("fascia_gold_top", (sw + 0.28, 0.30, 0.034), (cx, yb - 0.10, h1 + 0.30 + 0.1), gold_trim)
    M.box("fascia_gold_bot", (sw + 0.28, 0.30, 0.034), (cx, yb - 0.10, h1 - 0.50 + 0.1), gold_trim)
    made["sign"] = M.text(
        "sign",
        sign,
        0.52,
        (cx, yb - 0.26, h1 - 0.02 + 0.1),
        gold,
        font=KO_FONT,
        depth=0.055,
        bevel=0.005,
        tracking=1.06,
    )
    M.text(
        "sign_sub",
        sub,
        0.105,
        (cx, yb - 0.26, h1 - 0.38 + 0.1),
        ivory_emit,
        font=KO_FONT,
        depth=0.008,
        bevel=0.0,
        tracking=1.12,
    )

    # Vertical gold blade sign ("소도리")
    bx = sx0 - 0.04
    M.box("blade", (0.09, 0.44, 1.32), (bx - 0.05, yb - 0.32, h1 + 0.28), fascia_wood, bevel=0.01)
    for i, ch in enumerate(blade):
        M.text(f"blade_{i}", ch, 0.28, (bx - 0.11, yb - 0.32, h1 + 0.68 - i * 0.38), gold, font=KO_FONT, depth=0.02, facing="-X")
        M.text(f"blade_b{i}", ch, 0.28, (bx + 0.01, yb - 0.32, h1 + 0.68 - i * 0.38), gold, font=KO_FONT, depth=0.02, facing="+X")

    # --- upper townhouse & neighboring buildings -------------------------------------------------------------------
    h2 = 2.35
    z2 = h1 + 0.16
    M.box("apt", (sw + 0.1, depth + 0.25, h2), (cx, yb + depth / 2 + 0.15, z2 + h2 / 2), upper_blue)
    M.box("apt_cornice", (sw + 0.28, depth + 0.42, 0.14), (cx, yb + depth / 2 + 0.15, z2 + h2 + 0.07), wood_brown)
    M.box("bay_win", (1.65, 0.28, 1.25), (cx, yb - 0.10, z2 + 1.10), wood_brown, bevel=0.02)
    M.box("bay_glass", (1.42, 0.04, 0.96), (cx, yb - 0.24, z2 + 1.10), win_warm)
    for side in (-1.25, 1.25):
        M.box(f"upwin{side}", (0.52, 0.04, 0.82), (cx + side, yb - 0.02, z2 + 1.10), win_sky)
        M.box(f"upwin_sill{side}", (0.60, 0.08, 0.06), (cx + side, yb - 0.06, z2 + 0.66), cream_wall)

    lx0, lx1 = -3.45, -2.02
    lh = 2.95
    M.box("nb_left", (lx1 - lx0, depth + 0.1, lh), ((lx0 + lx1) / 2, yb + depth / 2 + 0.05, lh / 2 + 0.1), cream_wall)
    M.box("nb_left_win", (0.85, 0.03, 1.25), ((lx0 + lx1) / 2, yb - 0.02, 1.45), win_sky)
    M.box("nb_left_trim", (lx1 - lx0 + 0.06, 0.14, 0.12), ((lx0 + lx1) / 2, yb - 0.04, lh + 0.08), cream_wall)

    nx0, nx1 = 1.82, 3.45
    nh = 5.35
    made["tower"] = M.box("nb", (nx1 - nx0, depth + 0.45, nh), ((nx0 + nx1) / 2, yb + depth / 2 + 0.22, nh / 2 + 0.1), beige_siding)
    M.box("nb_roof", (nx1 - nx0 + 0.16, depth + 0.56, 0.12), ((nx0 + nx1) / 2, yb + depth / 2 + 0.22, nh + 0.14), wood_brown)
    for j in range(4):
        for k in range(2):
            on = (j + k) % 2 == 0
            M.box(f"nbw{j}{k}", (0.48, 0.03, 0.72), (nx0 + 0.46 + k * 0.72, yb - 0.01, 0.95 + j * 1.15), win_warm if on else win_sky)

    # --- sidewalk autumn tree next to the shop ---------------------------------------------------------------------
    _build_stylized_tree("shop_autumn_tree", 2.45, yb - 0.42, 0.10, 0.95, wood_brown, [leaf_gold, leaf_red, leaf_gold, leaf_green], r)

    # --- queue of 5 people waiting in line outside the 부동산 소도리 front door -----------------------------------
    queue_spots = [
        (door_x - 0.02, yb - 0.34, 0.0),     # #1 right at the entrance door
        (door_x - 0.36, yb - 0.52, -28.0),   # #2
        (door_x - 0.74, yb - 0.56, -65.0),   # #3
        (door_x - 1.14, yb - 0.54, -82.0),   # #4
        (door_x - 1.54, yb - 0.50, -88.0),   # #5
    ]
    for i, (px, py, yaw) in enumerate(queue_spots):
        _build_waiting_person(
            i + 1,
            px,
            py,
            0.10,
            yaw,
            coats[i % len(coats)],
            pants_dark if i % 2 == 0 else pants_beige,
            skin_mat,
            hair_dark if i % 2 == 0 else hair_brown,
            bag_leather,
            total_frames,
        )

    # --- classic streetlamp ----------------------------------------------------------------------------------------
    lx, ly = -3.15, -0.32
    M.cyl("lamp_pole", 0.048, 3.6, (lx, ly, 1.9), metal)
    M.cyl("lamp_base", 0.11, 0.35, (lx, ly, 0.26), metal)
    M.cyl("lamp_arm", 0.03, 0.92, (lx + 0.44, ly, 3.68), metal, axis="X")
    M.box("lamp_head", (0.34, 0.18, 0.08), (lx + 0.88, ly, 3.64), metal, bevel=0.01)
    M.box("lamp_lens", (0.28, 0.13, 0.02), (lx + 0.88, ly, 3.59), lamp_glow)
    M.spot("lamp_spot", (lx + 0.88, ly, 3.52), (lx + 1.0, ly - 0.35, 0.0), 140, "#FFD998", angle=85, blend=0.6, radius=0.14)

    # --- parked car on the sunlit silver road ----------------------------------------------------------------------
    cxr, cyr = 0.75, -1.05
    M.box("car_body", (1.78, 0.76, 0.34), (cxr, cyr, 0.36), car_paint, bevel=0.06)
    M.box("car_cabin", (0.96, 0.66, 0.30), (cxr - 0.1, cyr, 0.66), car_paint, bevel=0.07)
    M.box("car_glass", (0.98, 0.67, 0.20), (cxr - 0.1, cyr, 0.68), M.mat("carglass", "#223344", rough=0.02, coat=1.0))
    M.box("car_bumper_f", (0.06, 0.72, 0.07), (cxr - 0.89, cyr, 0.26), gold_trim)
    M.box("car_bumper_r", (0.06, 0.72, 0.07), (cxr + 0.89, cyr, 0.26), gold_trim)
    for dx in (-0.55, 0.55):
        for dy in (-0.38, 0.38):
            M.cyl(f"wheel{dx}{dy}", 0.16, 0.12, (cxr + dx, cyr + dy, 0.18), tyre, axis="Y")
            M.cyl(f"rim{dx}{dy}", 0.09, 0.13, (cxr + dx, cyr + dy, 0.18), gold_trim, axis="Y")
    for dy in (-0.25, 0.25):
        M.box(f"tail{dy}", (0.02, 0.12, 0.05), (cxr + 0.89, cyr + dy, 0.42), tail)
        M.box(f"head{dy}", (0.02, 0.14, 0.05), (cxr - 0.89, cyr + dy, 0.42), head)

    # --- two animated birds flying across the autumn sky at staggered times ---------------------------------------
    # Bird 1: enters early from upper-left and glides toward upper-right
    _build_flying_bird(
        "bird_1",
        start_pos=(-4.8, 0.2, 4.9),
        mid_pos=(-0.2, 1.0, 5.5),
        end_pos=(5.2, 1.8, 5.9),
        start_frame=1,
        end_frame=max(24, int(total_frames * 0.78)),
        body_mat=bird_white,
        tip_mat=bird_tip,
        scale=1.15,
    )
    # Bird 2: staggered departure — enters later and glides slightly lower
    _build_flying_bird(
        "bird_2",
        start_pos=(-5.4, -0.6, 4.1),
        mid_pos=(-0.8, 0.2, 4.7),
        end_pos=(4.6, 1.1, 5.2),
        start_frame=max(2, int(total_frames * 0.22)),
        end_frame=total_frames,
        body_mat=bird_white,
        tip_mat=bird_tip,
        scale=1.0,
    )

    # --- clear autumn sky & crisp golden afternoon sunlight --------------------------------------------------------
    M.world("#6AA6DD", 1.35, light_color="#DCEEFF", light_strength=1.15)
    M.sun("autumn_sun", (38, 14, -36), 5.2, "#FFE4B5", angle=1.5)
    M.area("sun_reflect_key", (-4.5, -6.5, 4.2), (0, -0.8, 0.5), 440, "#FFF0D4", size=5.5, glossy=True)
    M.area("shop_spill", (cx, yb + 0.5, 2.0), (cx, yb - 1.5, 0.0), 150, "#FFD8A4", size=sw - 0.5, size_y=0.5, glossy=False)
    M.area("sky_rim", (3.5, 6.5, 6.0), (0, 0, 1.8), 680, "#CBE4FF", size=5.0)
    ctx.facts["lights"] += 6
    return made
