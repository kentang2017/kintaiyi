"""九宗門取初傳，依《大六壬大全》判定優先序。

輸入為日干支與日上神（天盤臨於日干寄宮之上的地支）。
天盤旋轉量 d = (日上神 - 寄宮) mod 12，地支 z 上的天盤神為 (z + d) mod 12。
"""

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
GAN_WX = dict(zip(GAN, "木木火火土土金金水水"))
ZHI_WX = dict(zip(ZHI, "水土木木土火火土金金土水"))
JIGONG = dict(zip(GAN, "寅辰巳未巳未申戌亥丑"))
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
WUHE = dict(zip("甲乙丙丁戊己庚辛壬癸", "己庚辛壬癸甲乙丙丁戊"))
SANHE = {
    "寅": "寅午戌",
    "午": "寅午戌",
    "戌": "寅午戌",
    "申": "申子辰",
    "子": "申子辰",
    "辰": "申子辰",
    "巳": "巳酉丑",
    "酉": "巳酉丑",
    "丑": "巳酉丑",
    "亥": "亥卯未",
    "卯": "亥卯未",
    "未": "亥卯未",
}
XING = {"寅": "巳", "巳": "申", "申": "寅", "丑": "戌", "戌": "未", "未": "丑", "子": "卯", "卯": "子"}
SELF_XING = {"辰": "戌", "午": "子", "酉": "卯", "亥": "巳"}
CHONG = {
    "子": "午",
    "午": "子",
    "卯": "酉",
    "酉": "卯",
    "寅": "申",
    "申": "寅",
    "巳": "亥",
    "亥": "巳",
    "辰": "戌",
    "戌": "辰",
    "丑": "未",
    "未": "丑",
}
# 涉害權重：四孟 > 四仲 > 四季
TIER_WEIGHT = {**{z: 3 for z in "寅申巳亥"}, **{z: 2 for z in "子午卯酉"}, **{z: 1 for z in "辰戌丑未"}}


def _wx(ch):
    return GAN_WX.get(ch) or ZHI_WX.get(ch)


def _yy(ch):
    return "陽" if (GAN if ch in GAN else ZHI)[::2].count(ch) else "陰"


def _ke(a, b):
    """五行 a 克 b。"""
    return KE[_wx(a)] == _wx(b)


def _shift(z, n):
    return ZHI[(ZHI.index(z) + n) % 12]


def four_lessons(day, jishang):
    """回傳 [一課, 二課, 三課, 四課] 各為 (上神, 下神)，以及天盤映射函數。"""
    dg, dz = day
    d = (ZHI.index(jishang) - ZHI.index(JIGONG[dg])) % 12

    def sky(z):
        return _shift(z, d)

    y1 = (sky(JIGONG[dg]), dg)
    y2 = (sky(y1[0]), y1[0])
    y3 = (sky(dz), dz)
    y4 = (sky(y3[0]), y3[0])
    return [y1, y2, y3, y4], sky


def _select(lessons, cand, day, dg_yy):
    """在候選課中依比用（唯一同陰陽）、涉害（深淺後孟仲季）選出一課；回傳 (課序, 課體)。"""
    if len(cand) == 1:
        return cand[0], None
    matched = [i for i in cand if _yy(lessons[i][0]) == dg_yy]
    if len(matched) == 1:
        return matched[0], "比用"
    pool = matched if len(matched) >= 2 else cand

    def weight(i):
        # 一課臨日干寄宮，其餘課臨該課下神
        earth = JIGONG[day[0]] if i == 0 else lessons[i][1]
        return TIER_WEIGHT[earth]

    return max(pool, key=lambda i: (weight(i), -i)), "涉害"


def _dedupe_tops(lessons, idx):
    """同一上神只算一課（取課序最前者）。"""
    seen, out = set(), []
    for i in idx:
        if lessons[i][0] not in seen:
            seen.add(lessons[i][0])
            out.append(i)
    return out


def _xing_chain(first):
    def nxt(z, prev):
        if z in SELF_XING:
            return SELF_XING[z]
        x = XING[z]
        return CHONG[z] if x == prev else x

    second = nxt(first, None)
    return [first, second, nxt(second, first)]


def pick(day, jishang):
    """依優先序判定九宗門，回傳 dict(name, chu, three)。chu/three 為 None 表示尚未判定。"""
    dg, dz = day
    lessons, sky = four_lessons(day, jishang)
    d = (ZHI.index(jishang) - ZHI.index(JIGONG[dg])) % 12
    dg_yy = _yy(dg)
    zei = [i for i, (t, b) in enumerate(lessons) if _ke(b, t)]
    ke = [i for i, (t, b) in enumerate(lessons) if _ke(t, b)]
    zeike = _dedupe_tops(lessons, zei or ke)

    def zeike_chu():
        i, sub = _select(lessons, zeike, day, dg_yy)
        return lessons[i][0], sub or ("重審" if zei else "元首")

    def chain(first):
        second = sky(first)
        return [first, second, sky(second)]

    # 1. 伏吟
    if d == 0:
        if zeike:
            chu, _ = zeike_chu()
            return {"name": "伏吟", "chu": chu, "three": _xing_chain(chu)}
        chu = JIGONG[dg] if dg_yy == "陽" else dz
        return {"name": "伏吟", "chu": chu, "three": _xing_chain(chu)}

    # 2. 反吟
    if d == 6:
        if zeike:
            chu, _ = zeike_chu()
            return {"name": "反吟", "chu": chu, "three": [chu, CHONG[chu], chu]}
        if dz in "丑未":
            chu = "亥" if dz == "丑" else "巳"
            return {"name": "反吟", "chu": chu, "three": [chu, lessons[2][0], lessons[0][0]]}
        return {"name": "反吟", "chu": None, "three": None}

    # 3. 賊克（下賊上優先於上克下）
    if zeike:
        chu, sub = zeike_chu()
        return {"name": sub, "chu": chu, "three": chain(chu)}

    # 4. 八專：日干寄宮即日支，且無直接相克（不看遙克）
    if JIGONG[dg] == dz:
        if dg_yy == "陽":
            chu = _shift(lessons[0][0], 2)
        else:
            chu = _shift(lessons[3][0], -2)
        return {"name": "八專", "chu": chu, "three": [chu, lessons[0][0], lessons[0][0]]}

    # 5. 遙克：先「上神克日干」，無則「日干克上神」；僅檢查二、三、四課
    shang_ke_ri = [i for i in (1, 2, 3) if _ke(lessons[i][0], dg)]
    ri_ke_shang = [i for i in (1, 2, 3) if _ke(dg, lessons[i][0])]
    yao = shang_ke_ri or ri_ke_shang
    if yao:
        i, _ = _select(lessons, yao, day, dg_yy)
        chu = lessons[i][0]
        return {"name": "遙克", "chu": chu, "three": chain(chu)}

    # 6. 別責：四課不全（三個地盤位置）
    positions = {JIGONG[dg], lessons[0][0], dz, lessons[2][0]}
    if len(positions) == 3:
        if dg_yy == "陽":
            chu = _shift(JIGONG[WUHE[dg]], d)
        else:
            trio = SANHE[dz]
            chu = trio[(trio.index(dz) + 1) % 3]
        return {"name": "別責", "chu": chu, "three": [chu, lessons[0][0], lessons[0][0]]}

    # 7. 昴星：四課全備（四個地盤位置皆異）
    if len(positions) == 4:
        if dg_yy == "陽":
            chu = sky("酉")
            return {"name": "昴星", "chu": chu, "three": [chu, lessons[2][0], lessons[0][0]]}
        chu = _shift("酉", -d)
        return {"name": "昴星", "chu": chu, "three": [chu, lessons[0][0], lessons[2][0]]}

    return {"name": "未判定", "chu": None, "three": None}
