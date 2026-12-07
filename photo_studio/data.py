# 灯具、附件、遮挡/反光/柔光器材、相机、镜头、背景、色片、布光预设的数据表。
# 尺寸单位：米。beam = 光束角（半强度全角，度）。gain = 相对 18cm 标准罩的轴上增益（档）。
# 名字一律英文，界面显示时查 strings.py 翻译；品牌型号不翻译。


def _lin(hexstr):
    """sRGB 十六进制 → 线性 RGB。"""
    out = []
    for i in (0, 2, 4):
        c = int(hexstr[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


# ───────── 灯具 ─────────
# kind: FLASH（闪光，Ws）/ CONT（常亮，W，lux1m = 带标准罩 1 米处照度）。stops = 可调范围（档）。
# head: ('cyl', 直径, 长度) 或 ('box', 宽, 高, 长)
# style：灯头造型。ad = Godox 外拍灯（提手 + 后置电池），mono = 影室灯，profoto = 干净圆筒 + 圆屏，
#        prohead = 分体灯头，brick = AD200，speedlight = 机顶闪，cob = LED 常亮灯（散热片 + U 型支架），fresnel = 钨丝菲涅尔
def _fx(name, brand, kind, ws, stops, head, kelvin=5600, lux1m=None, style='ad'):
    return dict(name=name, brand=brand, kind=kind, ws=ws, stops=stops, head=head, kelvin=kelvin,
                lux1m=lux1m if lux1m else ws * 68.0, style=style)


FIXTURES = {
    'AD100PRO': _fx('Godox AD100Pro', 'Godox', 'FLASH', 100, 8, ('cyl', 0.076, 0.12)),
    'AD200PRO': _fx('Godox AD200Pro', 'Godox', 'FLASH', 200, 8, ('box', 0.075, 0.054, 0.172), style='brick'),
    'AD300PRO': _fx('Godox AD300Pro', 'Godox', 'FLASH', 300, 8, ('cyl', 0.10, 0.19)),
    'AD400PRO': _fx('Godox AD400Pro', 'Godox', 'FLASH', 400, 8, ('cyl', 0.102, 0.22)),
    'AD600PRO': _fx('Godox AD600Pro', 'Godox', 'FLASH', 600, 8, ('cyl', 0.125, 0.25)),
    'AD1200PRO': _fx('Godox AD1200Pro', 'Godox', 'FLASH', 1200, 8, ('cyl', 0.14, 0.20)),
    'V1': _fx('Godox V1 Speedlight', 'Godox', 'FLASH', 76, 8, ('box', 0.076, 0.06, 0.19), style='speedlight'),
    'DP600III': _fx('Godox DP600III', 'Godox', 'FLASH', 600, 6, ('cyl', 0.13, 0.30), style='mono'),
    'SL60W': _fx('Godox SL60W LED', 'Godox', 'CONT', 60, 5, ('box', 0.14, 0.14, 0.23), style='cob'),
    'SL150III': _fx('Godox SL150III LED', 'Godox', 'CONT', 150, 5, ('box', 0.16, 0.16, 0.28), style='cob'),
    'SL300III': _fx('Godox SL300III LED', 'Godox', 'CONT', 300, 5, ('box', 0.17, 0.17, 0.32), style='cob'),
    'A2': _fx('Profoto A2', 'Profoto', 'FLASH', 100, 9, ('cyl', 0.08, 0.165), style='profoto'),
    'A10': _fx('Profoto A10 Speedlight', 'Profoto', 'FLASH', 76, 9, ('box', 0.075, 0.075, 0.165), style='speedlight'),
    'B10X': _fx('Profoto B10X', 'Profoto', 'FLASH', 250, 10, ('cyl', 0.11, 0.175), style='profoto'),
    'B10XPLUS': _fx('Profoto B10X Plus', 'Profoto', 'FLASH', 500, 10, ('cyl', 0.11, 0.235), style='profoto'),
    'D2_500': _fx('Profoto D2 500', 'Profoto', 'FLASH', 500, 10, ('cyl', 0.13, 0.31), style='profoto_h'),
    'D2_1000': _fx('Profoto D2 1000', 'Profoto', 'FLASH', 1000, 10, ('cyl', 0.13, 0.31), style='profoto_h'),
    'PROD3': _fx('Profoto Pro-D3 1250', 'Profoto', 'FLASH', 1250, 11, ('cyl', 0.135, 0.33), style='profoto_h'),
    'PRO11': _fx('Profoto Pro-11 + ProHead', 'Profoto', 'FLASH', 2400, 11, ('cyl', 0.10, 0.23), style='prohead'),
    'LS300D': _fx('Aputure LS 300d II LED', 'Aputure', 'CONT', 300, 6, ('box', 0.17, 0.17, 0.30), lux1m=45000, style='cob'),
    'LS600D': _fx('Aputure LS 600d Pro LED', 'Aputure', 'CONT', 600, 6, ('box', 0.2, 0.2, 0.36), lux1m=76000, style='cob'),
    'FORZA500': _fx('Nanlite Forza 500 II LED', 'Nanlite', 'CONT', 500, 6, ('box', 0.18, 0.18, 0.33), lux1m=66000, style='cob'),
    'BULB60': _fx('Tungsten Bulb 60W', 'Practical', 'CONT', 60, 4, ('cyl', 0.03, 0.05), kelvin=2700, lux1m=330, style='socket'),
    'BULB100': _fx('Tungsten Bulb 100W', 'Practical', 'CONT', 100, 4, ('cyl', 0.03, 0.05), kelvin=2850, lux1m=600, style='socket'),
    'CANDLE': _fx('Candle', 'Practical', 'CONT', 1, 2, ('cyl', 0.05, 0.12), kelvin=1850, lux1m=6, style='candle'),
    'AR400': _fx('Godox AR400 Ring Flash', 'Godox', 'FLASH', 400, 8, ('cyl', 0.05, 0.08), style='ring'),
    'ARRI650': _fx('ARRI 650 Plus Tungsten', 'ARRI', 'CONT', 650, 4, ('box', 0.22, 0.24, 0.24),
                   kelvin=3200, lux1m=9000, style='fresnel'),
}

# ───────── 附件 ─────────
# optic: AREA（面光：柔光箱、反光罩…）/ POINT（球形：灯笼、裸灯）/ SPOT（聚光：菲涅尔、投影）
# body: softbox / bowl / umbrella（反光伞，灯头反向）/ shoot（透射伞）/ lantern / barrel / bare
# zoom: (最窄光束角, 最宽光束角, 最窄时增益, 最宽时增益)
MODIFIERS = {}


def _md(key, name, cat, body, optic='AREA', **kw):
    d = dict(name=name, cat=cat, body=body, optic=optic, zoom=None, gobo=False, sides=32, curve=0.5,
             inner='silver')
    d.update(kw)
    MODIFIERS[key] = d


def _soft(key, name, w, h, depth, gain, cat='Softbox'):
    _md(key, name, cat, 'softbox', shape='RECT', w=w, h=h, depth=depth, beam=110, gain=gain)


def _bowl(key, name, cat, dia, depth, beam, gain, sides=32, curve=0.5, inner='silver', zoom=None):
    _md(key, name, cat, 'bowl', shape='DISK', w=dia, depth=depth, beam=beam, gain=gain, sides=sides,
        curve=curve, inner=inner, zoom=zoom)


def _umb(key, name, dia, depth, beam, gain, inner, body='umbrella'):
    _md(key, name, 'Umbrella', body, shape='DISK', w=dia, depth=depth, beam=beam, gain=gain, sides=16,
        inner=inner)


# 硬光 / 反光罩
_bowl('STD', 'Standard Reflector 18cm', 'Hard', 0.18, 0.13, 65, 0.0)
_bowl('P_ZOOM', 'Profoto Zoom Reflector', 'Hard', 0.24, 0.20, 75, 0.3, zoom=(35, 105, 1.2, -0.6))
_bowl('P_OCFZOOM', 'Profoto OCF Zoom Reflector', 'Hard', 0.17, 0.12, 70, 0.0, zoom=(55, 85, 0.3, -0.2))
_bowl('P_MAGNUM', 'Profoto Magnum Reflector', 'Hard', 0.34, 0.21, 50, 1.0)
_bowl('P_OCFMAGNUM', 'Profoto OCF Magnum Reflector', 'Hard', 0.20, 0.14, 55, 0.8)
_bowl('P_NARROW', 'Profoto Narrow Beam Reflector', 'Hard', 0.31, 0.30, 32, 1.6)
_bowl('SNOOT', 'Snoot', 'Hard', 0.06, 0.22, 18, -2.0, sides=24, curve=1.0)
_md('BARE', 'Bare Bulb', 'Hard', 'bare', 'POINT', shape='SPHERE', w=0.06, depth=0.04, beam=360, gain=-2.3)
_md('DOME', 'Dome Diffuser', 'Hard', 'bare', 'POINT', shape='SPHERE', w=0.09, depth=0.06, beam=360, gain=-2.6)
_md('FRESNEL', 'Fresnel Spot', 'Spot', 'barrel', 'SPOT', shape='SPOT', w=0.15, depth=0.20, beam=30, gain=1.5,
    zoom=(15, 55, 2.5, 0.3), blend=0.6, radius=0.04)
_md('PROJECTOR', 'Projection Spot + Gobo', 'Spot', 'barrel', 'SPOT', shape='SPOT', w=0.10, depth=0.32,
    beam=25, gain=-1.0, zoom=(12, 40, -0.3, -2.0), blend=0.04, radius=0.006, gobo=True)
# 柔光箱
_soft('SB6060', 'Softbox 60×60', 0.6, 0.6, 0.38, -1.6)
_soft('SB6090', 'Softbox 60×90', 0.6, 0.9, 0.40, -1.7)
_soft('SB90120', 'Softbox 90×120', 0.9, 1.2, 0.55, -1.8)
_soft('SB120180', 'Softbox 120×180', 1.2, 1.8, 0.70, -2.0)
_soft('P_OCF23', "Profoto OCF Softbox 2×3'", 0.6, 0.9, 0.38, -1.7)
_soft('P_RFI34', "Profoto RFi Softbox 3×4'", 0.9, 1.2, 0.58, -1.8)
_soft('P_RFI46', "Profoto RFi Softbox 4×6'", 1.2, 1.8, 0.72, -2.0)
# 长条
_soft('ST3090', 'Strip 30×90', 0.3, 0.9, 0.33, -1.9, 'Strip')
_soft('ST30120', 'Strip 30×120', 0.3, 1.2, 0.38, -2.0, 'Strip')
_soft('ST30180', 'Strip 30×180', 0.3, 1.8, 0.45, -2.2, 'Strip')
_soft('ST35160', 'Godox Strip 35×160', 0.35, 1.6, 0.45, -2.1, 'Strip')
_soft('P_OCF13', "Profoto OCF Strip 1×3'", 0.3, 0.9, 0.30, -1.9, 'Strip')
_soft('P_RFI16', "Profoto RFi Strip 1×6'", 0.3, 1.8, 0.45, -2.2, 'Strip')
# 八角
_bowl('OCTA60', 'Octabox 60', 'Octa', 0.60, 0.35, 110, -1.5, sides=8, curve=1.0)
_bowl('OCTA90', 'Octabox 90', 'Octa', 0.90, 0.45, 110, -1.7, sides=8, curve=1.0)
_bowl('OCTA120', 'Octabox 120', 'Octa', 1.20, 0.55, 110, -1.8, sides=8, curve=1.0)
_bowl('OCTA150', 'Octabox 150', 'Octa', 1.50, 0.65, 110, -2.0, sides=8, curve=1.0)
_bowl('OCTA210', "Profoto RFi Octa 7'", 'Octa', 2.10, 0.85, 110, -2.3, sides=8, curve=1.0)
_bowl('P_OCFOCTA2', "Profoto OCF Octa 2'", 'Octa', 0.60, 0.33, 110, -1.5, sides=8, curve=1.0)
_bowl('P_OCFOCTA3', "Profoto OCF Octa 3'", 'Octa', 0.90, 0.43, 110, -1.7, sides=8, curve=1.0)
_bowl('P_CLIC23', "Profoto Clic Octa 2.3'", 'Octa', 0.70, 0.30, 110, -1.6, sides=8, curve=1.0)
_bowl('P_CLIC27', "Profoto Clic Octa 2.7'", 'Octa', 0.80, 0.34, 110, -1.7, sides=8, curve=1.0)
# 深口抛物线
_bowl('PARA70', 'Godox Parabolic P70', 'Parabolic', 0.70, 0.52, 70, -0.9, sides=16)
_bowl('PARA90', 'Godox Parabolic P90', 'Parabolic', 0.90, 0.65, 70, -1.0, sides=16)
_bowl('PARA120', 'Godox Parabolic P120', 'Parabolic', 1.20, 0.85, 70, -1.1, sides=16)
_bowl('PARA158', 'Godox Parabolic P158', 'Parabolic', 1.58, 1.10, 70, -1.2, sides=16)
_bowl('GIANT150', 'Profoto Giant 150', 'Parabolic', 1.50, 0.75, 55, -0.3, sides=24)
_bowl('GIANT180', 'Profoto Giant 180', 'Parabolic', 1.80, 0.90, 55, -0.3, sides=24)
_bowl('GIANT240', 'Profoto Giant 240', 'Parabolic', 2.40, 1.20, 55, -0.4, sides=24)
# 美人碟 / 雷达罩
_bowl('DISH55W', 'Beauty Dish White 55', 'Beauty Dish', 0.55, 0.17, 80, -1.0, inner='white')
_bowl('DISH55S', 'Beauty Dish Silver 55', 'Beauty Dish', 0.55, 0.17, 60, -0.3)
_bowl('P_SOFTLIGHT', 'Profoto Softlight Reflector White', 'Beauty Dish', 0.52, 0.18, 65, -0.8, inner='white')
_bowl('P_OCFBDW', "Profoto OCF Beauty Dish White 2'", 'Beauty Dish', 0.60, 0.22, 80, -1.2, inner='white')
_bowl('P_OCFBDS', "Profoto OCF Beauty Dish Silver 2'", 'Beauty Dish', 0.60, 0.22, 60, -0.5)
# 伞
_umb('UMB_W85', 'Umbrella Deep White S 85', 0.85, 0.30, 110, -1.3, 'white')
_umb('UMB_W105', 'Umbrella Deep White M 105', 1.05, 0.38, 110, -1.3, 'white')
_umb('UMB_W130', 'Umbrella Deep White L 130', 1.30, 0.47, 110, -1.4, 'white')
_umb('UMB_W165', 'Umbrella Deep White XL 165', 1.65, 0.60, 110, -1.5, 'white')
_umb('UMB_S85', 'Umbrella Deep Silver S 85', 0.85, 0.30, 90, -0.5, 'silver')
_umb('UMB_S105', 'Umbrella Deep Silver M 105', 1.05, 0.38, 90, -0.5, 'silver')
_umb('UMB_S130', 'Umbrella Deep Silver L 130', 1.30, 0.47, 90, -0.6, 'silver')
_umb('UMB_S165', 'Umbrella Deep Silver XL 165', 1.65, 0.60, 90, -0.7, 'silver')
_umb('UMB_T105', 'Umbrella Translucent M 105', 1.05, 0.30, 120, -1.8, 'white', body='shoot')
_umb('UMB_T130', 'Umbrella Translucent L 130', 1.30, 0.37, 120, -1.9, 'white', body='shoot')
# LED 灯管 / 平板（自带发光面）
_md('TUBE60', 'LED Tube 60', 'LED', 'panel', shape='RECT', w=0.045, h=0.58, depth=0.045, beam=120, gain=-1.6)
_md('TUBE120', 'LED Tube 120', 'LED', 'panel', shape='RECT', w=0.045, h=1.17, depth=0.045, beam=120, gain=-1.8)
_md('PANEL30', 'LED Panel 30×30', 'LED', 'panel', shape='RECT', w=0.3, h=0.3, depth=0.05, beam=110, gain=-1.0)
_md('PANEL60', 'LED Panel 60×60', 'LED', 'panel', shape='RECT', w=0.6, h=0.6, depth=0.06, beam=110, gain=-1.3)
# 实用灯 / 环形灯
_md('BULB', 'Bulb', 'Practical', 'bulb', 'POINT', shape='SPHERE', w=0.06, depth=0.11, beam=360, gain=-2.3)
_md('FLAME', 'Candle Flame', 'Practical', 'flame', 'POINT', shape='SPHERE', w=0.012, depth=0.0, beam=360, gain=-2.3)
_md('RING', 'Ring Reflector', 'Hard', 'ring', shape='DISK', w=0.2, depth=0.05, beam=95, gain=-0.8)
# 灯笼
_md('LANTERN65', 'Lantern 65', 'Lantern', 'lantern', 'POINT', shape='SPHERE', w=0.65, depth=0.5, beam=360, gain=-2.3)
_md('LANTERN85', 'Lantern 85', 'Lantern', 'lantern', 'POINT', shape='SPHERE', w=0.85, depth=0.65, beam=360, gain=-2.4)

MOD_CATS = ['Softbox', 'Strip', 'Octa', 'Parabolic', 'Beauty Dish', 'Umbrella', 'Lantern', 'LED', 'Hard', 'Spot', 'Practical']

# 蜂巢：光束角（度）、轴上损失（档）
GRIDS = {'NONE': None, 'G10': (10, -2.0), 'G20': (20, -1.3), 'G30': (30, -1.0), 'G40': (40, -0.7)}
GRID_NAMES = {'NONE': 'None', 'G10': '10°', 'G20': '20°', 'G30': '30°', 'G40': '40°'}

# 图案片（投影聚光用）
GOBOS = {'NONE': 'None', 'WINDOW': 'Window', 'BLINDS': 'Blinds', 'LEAVES': 'Leaves', 'SLIT': 'Slit',
         'DOTS': 'Dots'}

# 色片（线性 RGB 乘色）
GELS = {
    'NONE': ('No Gel', None),
    'CTO': ('Full CTO', (1.0, 0.56, 0.24)),
    'CTO2': ('1/2 CTO', (1.0, 0.76, 0.52)),
    'CTB': ('Full CTB', (0.42, 0.62, 1.0)),
    'CTB2': ('1/2 CTB', (0.70, 0.82, 1.0)),
    'RED': ('Red', (1.0, 0.02, 0.015)),
    'ORANGE': ('Orange', (1.0, 0.28, 0.02)),
    'YELLOW': ('Yellow', (1.0, 0.80, 0.08)),
    'GREEN': ('Green', (0.08, 1.0, 0.12)),
    'CYAN': ('Cyan', (0.04, 0.80, 1.0)),
    'BLUE': ('Blue', (0.02, 0.08, 1.0)),
    'PURPLE': ('Purple', (0.40, 0.08, 1.0)),
    'MAGENTA': ('Magenta', (1.0, 0.04, 0.55)),
    'PINK': ('Pink', (1.0, 0.38, 0.55)),
    'CUSTOM': ('Custom', None),
}

# ───────── 遮挡 / 反光 / 柔光 / 布景 ─────────
# geo: panel（平板，frame=带框）/ disk / vflat / curtain / blinds / window
CARDS = {}


def _cd(key, name, cat, geo, w, h, mat, height, frame=False, d=0.006, mat2=None):
    CARDS[key] = dict(name=name, cat=cat, geo=geo, w=w, h=h, mat=mat, height=height, frame=frame, d=d, mat2=mat2)


# 透光材料（材质键 'dif_<键>'）：(名称, 减光档数, 扩散比例, 类型, 颜色)
# 减光档数取厂家公布值（LEE 官方色板 / B&H 技术参数 / 行业通用值），透过率 = 2^−档数。
# 扩散比例 = 透过的光里被打散成柔光的部分；剩下的直接穿过去（还能看见光源的影子、在主体上留下硬影）。
# 类型：gel 柔光纸 / fabric 柔光布 / net 黑网（不散射，只挡光）/ glass 玻璃 / acrylic 亚克力（后两者表面有菲涅尔反光）
DIFFUSERS = {
    'L216': ('LEE 216 Full White Diffusion', 1.5, 0.97, 'gel', (1.0, 1.0, 1.0)),
    'L250': ('LEE 250 Half White Diffusion', 0.75, 0.85, 'gel', (1.0, 1.0, 1.0)),
    'L251': ('LEE 251 Quarter White Diffusion', 1 / 3, 0.6, 'gel', (1.0, 1.0, 1.0)),
    'L252': ('LEE 252 Eighth White Diffusion', 0.25, 0.4, 'gel', (1.0, 1.0, 1.0)),
    'L410': ('LEE 410 Opal Frost', 0.5, 0.55, 'gel', (1.0, 1.0, 1.0)),
    'L129': ('LEE 129 Heavy Frost', 2.0, 0.97, 'gel', (1.0, 1.0, 1.0)),
    'TRACING': ('Tracing Paper', 1.0, 0.85, 'gel', (1.0, 0.99, 0.97)),
    'GRID1': ('Full Grid Cloth', 2.5, 0.95, 'fabric', (1.0, 1.0, 1.0)),
    'GRID2': ('1/2 Grid Cloth', 2.0, 0.92, 'fabric', (1.0, 1.0, 1.0)),
    'GRID4': ('1/4 Grid Cloth', 1.0, 0.85, 'fabric', (1.0, 1.0, 1.0)),
    'SILK': ('Silk', 1.0, 0.75, 'fabric', (1.0, 1.0, 1.0)),
    'MUSLIN_B': ('Bleached Muslin', 2.0, 0.98, 'fabric', (1.0, 1.0, 1.0)),
    'MUSLIN_U': ('Unbleached Muslin', 2.5, 0.98, 'fabric', (1.0, 0.93, 0.82)),
    'NET1': ('Single Net', 0.5, 0.0, 'net', (1.0, 1.0, 1.0)),
    'NET2': ('Double Net', 1.0, 0.0, 'net', (1.0, 1.0, 1.0)),
    'GLASS': ('Clear Glass', 0.12, 0.0, 'glass', (0.97, 1.0, 0.98)),
    'FROST_G': ('Frosted Glass', 0.3, 0.6, 'glass', (0.98, 1.0, 0.99)),
    'ACR_OPAL': ('Opal Acrylic 3 mm', 1.3, 0.99, 'acrylic', (1.0, 1.0, 1.0)),
}


_cd('FLAG3090', 'Black Flag 30×90', 'Flag', 'panel', 0.3, 0.9, 'black', 1.5, True)
_cd('FLAG6090', 'Black Flag 60×90', 'Flag', 'panel', 0.6, 0.9, 'black', 1.5, True)
_cd('FLOPPY', 'Black Floppy 120×120', 'Flag', 'panel', 1.2, 1.2, 'black', 1.5, True)
_cd('VFLAT_B', 'V-Flat Black 120×240', 'Flag', 'vflat', 1.2, 2.4, 'black', 1.2)
_cd('CARD_W', 'White Card 50×70', 'Reflector', 'panel', 0.5, 0.7, 'white', 1.2)
_cd('WHITE', 'White Board 100×200', 'Reflector', 'panel', 1.0, 2.0, 'white', 1.0)
_cd('VFLAT_W', 'V-Flat White 120×240', 'Reflector', 'vflat', 1.2, 2.4, 'white', 1.2)
_cd('VFLAT_S', 'V-Flat Silver 120×240', 'Reflector', 'vflat', 1.2, 2.4, 'silver', 1.2)
_cd('REF_W', 'White Reflector 110', 'Reflector', 'disk', 1.1, 1.1, 'white', 1.3)
_cd('REF_S', 'Silver Reflector 110', 'Reflector', 'disk', 1.1, 1.1, 'silver', 1.3)
_cd('REF_G', 'Gold Reflector 110', 'Reflector', 'disk', 1.1, 1.1, 'gold', 1.3)
_cd('MIRROR', 'Mirror 30×40', 'Reflector', 'panel', 0.3, 0.4, 'mirror', 1.2, True)
_cd('SCRIM100', 'Scrim 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L250', 1.5, True)
_cd('SCRIM150', 'Scrim 150×200', 'Diffusion', 'panel', 1.5, 2.0, 'dif_L250', 1.3, True)
_cd('SCRIM240', 'Scrim 240×240', 'Diffusion', 'panel', 2.4, 2.4, 'dif_L250', 1.4, True)
_cd('DIFFROLL', 'Diffusion Paper 150×220', 'Diffusion', 'panel', 1.5, 2.2, 'dif_L216', 1.25)
_cd('CURTAIN', 'Sheer Curtain 150×220', 'Set', 'curtain', 1.5, 2.2, 'sheer', 1.2)
_cd('BLINDS', 'Window Blinds 120×150', 'Set', 'blinds', 1.2, 1.5, 'white', 1.5)
_cd('WINDOW', 'Window Frame 120×150', 'Set', 'window', 1.2, 1.5, 'black', 1.5)
# 黑网：只挡光不散射（单层 ½ 档、双层 1 档）
_cd('NET1_6090', 'Single Net 60×90', 'Net', 'panel', 0.6, 0.9, 'dif_NET1', 1.5, True)
_cd('NET2_6090', 'Double Net 60×90', 'Net', 'panel', 0.6, 0.9, 'dif_NET2', 1.5, True)
_cd('NET1_120', 'Single Net 120×120', 'Net', 'panel', 1.2, 1.2, 'dif_NET1', 1.5, True)
_cd('NET2_120', 'Double Net 120×120', 'Net', 'panel', 1.2, 1.2, 'dif_NET2', 1.5, True)
# 泡沫板 / KT 板
_cd('POLY_120240', 'Polystyrene Board 120×240', 'Board', 'panel', 1.2, 2.4, 'poly', 1.2, d=0.05)
_cd('POLY_100200', 'Polystyrene Board 100×200', 'Board', 'panel', 1.0, 2.0, 'poly', 1.0, d=0.05)
_cd('KT_5070', 'Foam Core White 50×70', 'Board', 'panel', 0.5, 0.7, 'white', 1.2, d=0.005)
_cd('KT_70100', 'Foam Core White 70×100', 'Board', 'panel', 0.7, 1.0, 'white', 1.2, d=0.005)
_cd('KT_BW', 'Foam Core Black / White 70×100', 'Board', 'board2', 0.7, 1.0, 'white', 1.2, d=0.005, mat2='black')
# 蝴蝶布架（顶光 / 大面积柔光）
_cd('BF6_GRID1', 'Butterfly 6×6 Full Grid Cloth', 'Diffusion', 'panel', 1.8, 1.8, 'dif_GRID1', 1.6, True)
_cd('BF6_GRID2', 'Butterfly 6×6 1/2 Grid Cloth', 'Diffusion', 'panel', 1.8, 1.8, 'dif_GRID2', 1.6, True)
_cd('BF6_GRID4', 'Butterfly 6×6 1/4 Grid Cloth', 'Diffusion', 'panel', 1.8, 1.8, 'dif_GRID4', 1.6, True)
_cd('BF6_SILK', 'Butterfly 6×6 Silk', 'Diffusion', 'panel', 1.8, 1.8, 'dif_SILK', 1.6, True)
_cd('BF8_GRID1', 'Butterfly 8×8 Full Grid Cloth', 'Diffusion', 'panel', 2.4, 2.4, 'dif_GRID1', 1.7, True)
_cd('BF8_MUSLIN', 'Butterfly 8×8 Unbleached Muslin', 'Diffusion', 'panel', 2.4, 2.4, 'dif_MUSLIN_U', 1.7, True)
_cd('BF12_GRID1', 'Butterfly 12×12 Full Grid Cloth', 'Diffusion', 'panel', 3.6, 3.6, 'dif_GRID1', 2.0, True)
# 柔光纸框（Scrim Jim 100×100）
_cd('GEL_L216', 'LEE 216 Frame 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L216', 1.5, True, d=0.002)
_cd('GEL_L250', 'LEE 250 Frame 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L250', 1.5, True, d=0.002)
_cd('GEL_L251', 'LEE 251 Frame 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L251', 1.5, True, d=0.002)
_cd('GEL_L252', 'LEE 252 Frame 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L252', 1.5, True, d=0.002)
_cd('GEL_L410', 'LEE 410 Opal Frost Frame 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L410', 1.5, True, d=0.002)
_cd('GEL_L129', 'LEE 129 Heavy Frost Frame 100×100', 'Diffusion', 'panel', 1.0, 1.0, 'dif_L129', 1.5, True, d=0.002)
_cd('TRACING', 'Tracing Paper 100×150', 'Diffusion', 'panel', 1.0, 1.5, 'dif_TRACING', 1.3, True, d=0.002)
# 玻璃 / 亚克力（透过拍、产品倒影、底光）
_cd('GLASS_70100', 'Clear Glass 70×100', 'Glass', 'panel', 0.7, 1.0, 'dif_GLASS', 1.2, d=0.006)
_cd('FROST_70100', 'Frosted Glass 70×100', 'Glass', 'panel', 0.7, 1.0, 'dif_FROST_G', 1.2, d=0.006)
_cd('ACR_OPAL', 'Opal Acrylic 60×90', 'Glass', 'panel', 0.6, 0.9, 'dif_ACR_OPAL', 1.2, d=0.003)
_cd('ACR_BLACK', 'Black Acrylic 60×90', 'Glass', 'panel', 0.6, 0.9, 'acr_black', 1.2, d=0.003)
_cd('ACR_WHITE', 'White Acrylic 60×90', 'Glass', 'panel', 0.6, 0.9, 'acr_white', 1.2, d=0.003)
# 斑驳光
_cd('COOKIE', 'Cucoloris 60×90', 'Set', 'panel', 0.6, 0.9, 'cookie', 1.5, d=0.012)
_cd('COOKIE_BIG', 'Cucoloris 120×120', 'Set', 'panel', 1.2, 1.2, 'cookie', 1.6, d=0.012)

CARD_CATS = ['Flag', 'Net', 'Reflector', 'Board', 'Diffusion', 'Glass', 'Set']


# ───────── 就地替换型号时的“同类” ─────────
def card_siblings(key):
    """和这块板同类的其它板：同一种造型的排前面（V 板的黑 / 白 / 银），再是同一类别的。"""
    cd = CARDS[key]
    same_geo = [k for k, v in CARDS.items() if v['geo'] == cd['geo'] and cd['geo'] != 'panel']
    return same_geo + [k for k, v in CARDS.items() if v['cat'] == cd['cat'] and k not in same_geo]


SPECIAL_STYLES = {'socket': 'BULB', 'candle': 'FLAME', 'ring': 'RING'}     # 这几种灯只配自己的“附件”


def fixture_siblings(key):
    """同类灯头：闪光换闪光、常亮换常亮，同品牌排前面；灯泡 / 蜡烛 / 环闪只在自己那一类里换。"""
    fx = FIXTURES[key]
    if fx['style'] in SPECIAL_STYLES:
        return [k for k, v in FIXTURES.items() if v['style'] == fx['style']]
    ks = [k for k, v in FIXTURES.items() if v['kind'] == fx['kind'] and v['style'] not in SPECIAL_STYLES]
    return [k for k in ks if FIXTURES[k]['brand'] == fx['brand']] + [k for k in ks if FIXTURES[k]['brand'] != fx['brand']]


def modifiers_for(fixture):
    """这个灯头能装的附件。"""
    sp = SPECIAL_STYLES.get(FIXTURES[fixture]['style'])
    if sp:
        return [sp]
    return [k for k in MODIFIERS if k not in SPECIAL_STYLES.values()]


def modifier_siblings(key, fixture=None):
    ok = modifiers_for(fixture) if fixture else list(MODIFIERS)
    return [k for k in ok if MODIFIERS[k]['cat'] == MODIFIERS[key]['cat']]

# ───────── 相机 ─────────
BODIES = {
    'A7M5': dict(name='Sony α7 V', sw=35.9, sh=23.9),
    'A7RV': dict(name='Sony α7R V', sw=35.7, sh=23.8),
    'A1': dict(name='Sony α1 II', sw=35.9, sh=24.0),
    'R5': dict(name='Canon EOS R5 II', sw=36.0, sh=24.0),
    'R6': dict(name='Canon EOS R6 II', sw=35.9, sh=23.9),
    'Z8': dict(name='Nikon Z8', sw=35.9, sh=23.9),
    'ZF': dict(name='Nikon Zf', sw=35.9, sh=23.9),
    'SL3': dict(name='Leica SL3', sw=36.0, sh=24.0),
    'XT5': dict(name='Fujifilm X-T5 (APS-C)', sw=23.5, sh=15.6),
    'A6700': dict(name='Sony α6700 (APS-C)', sw=23.3, sh=15.5),
    'GFX': dict(name='Fujifilm GFX100S II (44×33)', sw=43.8, sh=32.9),
    'X2D': dict(name='Hasselblad X2D II (44×33)', sw=43.8, sh=32.9),
    'IQ4': dict(name='Phase One IQ4 150 (54×40)', sw=53.4, sh=40.0),
}

# 画幅比例（长边:短边）。相机里选了以后是裁传感器：视角跟着变窄，出片尺寸也按这个比例
ASPECTS = {'A32': (3, 2), 'A43': (4, 3), 'A54': (5, 4), 'A11': (1, 1), 'A169': (16, 9)}
ASPECT_ORDER = ('A32', 'A43', 'A54', 'A11', 'A169')


LENSES = {
    'L24': dict(name='24mm f/1.4', focal=24, fmax=1.4, len=0.092, dia=0.075),
    'L35': dict(name='35mm f/1.4', focal=35, fmax=1.4, len=0.096, dia=0.076),
    'L50': dict(name='50mm f/1.2', focal=50, fmax=1.2, len=0.108, dia=0.087),
    'L85': dict(name='85mm f/1.4', focal=85, fmax=1.4, len=0.107, dia=0.085),
    'L100': dict(name='100mm f/2.8 Macro', focal=100, fmax=2.8, len=0.130, dia=0.079),
    'L135': dict(name='135mm f/1.8', focal=135, fmax=1.8, len=0.127, dia=0.090),
    'Z1635': dict(name='16-35mm f/2.8', focal=24, fmax=2.8, len=0.112, dia=0.088),
    'Z2470': dict(name='24-70mm f/2.8', focal=50, fmax=2.8, len=0.120, dia=0.088),
    'Z70200': dict(name='70-200mm f/2.8', focal=135, fmax=2.8, len=0.200, dia=0.088),
    'TS90': dict(name='90mm f/2.8 Tilt-Shift', focal=90, fmax=2.8, len=0.117, dia=0.087),
}

# ───────── 背景 ─────────
BACKDROPS = {'PAPER': ('Paper', 'Seamless Paper'), 'FABRIC': ('Canvas', 'Painted Canvas'),
             'CYC': ('Cyc', 'Cyclorama'), 'TEXTURE': ('Texture', 'Textured Backdrop'), 'NONE': ('None', 'No Backdrop'),
             'VOID': ('Black', 'Black Void')}

# 灯架
STANDS = {'STAND': 'Light Stand', 'CSTAND': 'C-Stand + Boom', 'NONE': 'Hidden'}
# 环境
ENVS = {'STUDIO': ('Dark', 'Blacked-out Studio'), 'SKY': ('Daylight', 'Sun and Sky'), 'HDRI': ('HDRI', 'HDRI Image')}
WIDTHS = {'W135': ('1.35 m', 1.35), 'W272': ('2.72 m', 2.72), 'W356': ('3.56 m', 3.56)}

PAPERS = {k: (n, _lin(h)) for k, n, h in (
    ('WHITE', 'Super White', 'F2F2F0'), ('ARCTIC', 'Arctic White', 'E6E9EC'), ('IVORY', 'Ivory', 'E9DFC9'),
    ('FASHION', 'Fashion Grey', 'A9A9A7'), ('STORM', 'Storm Grey', '777A7D'), ('GREY', 'Neutral Grey', '767676'),
    ('THUNDER', 'Thunder Grey', '3F4144'), ('BLACK', 'Black', '1A1A1A'),
    ('BEIGE', 'Beige', 'C9B091'), ('SAND', 'Sand', 'D2B48C'), ('SUEDE', 'Suede', '9A7150'),
    ('COCOA', 'Cocoa', '4B3428'), ('ORANGE', 'Orange', 'E8742A'), ('YELLOW', 'Deep Yellow', 'F2B81F'),
    ('CANARY', 'Canary', 'F4E36B'), ('RED', 'Primary Red', 'C4202A'), ('CRIMSON', 'Crimson', '7E1823'),
    ('CORAL', 'Coral', 'EE7D6B'), ('PINK', 'Carnation Pink', 'F2B6C1'), ('PURPLE', 'Purple', '6B3F8F'),
    ('LILAC', 'Lilac', 'B9A6D3'), ('NAVY', 'Navy', '1F2C4D'), ('STUDIOBLUE', 'Studio Blue', '1E56A8'),
    ('SKY', 'Sky Blue', '79B4E0'), ('MIST', 'Blue Mist', 'B4CBD9'), ('TEAL', 'Teal', '1D7A80'),
    ('MINT', 'Mint Green', 'A9D9C0'), ('EVERGREEN', 'Evergreen', '1F5A3A'), ('OLIVE', 'Olive', '5F6338'),
    ('CHROMA', 'Chroma Green', '2EAF4A'),
)}
PAPERS['CUSTOM'] = ('Custom', None)

# 手绘油画布：(暗部色, 亮部色)
FABRICS = {k: (n, _lin(a), _lin(b)) for k, n, a, b in (
    ('MASTER', 'Old Master Grey', '2F3133', '8A8C8C'), ('CHARCOAL', 'Charcoal', '151617', '4A4C4F'),
    ('BROWN', 'Warm Brown', '2E1E15', '8F6A4B'), ('SAND', 'Sandstone', '7B684F', 'D0BC9C'),
    ('OLIVE', 'Olive', '25291A', '747A52'), ('SAGE', 'Sage', '4E5A4C', 'A9B3A1'),
    ('BLUEGREY', 'Blue Grey', '1E2A36', '6F8496'), ('NAVY', 'Midnight Blue', '0E1524', '36486B'),
    ('BURGUNDY', 'Burgundy', '2A0E12', '7A2E36'), ('ROSE', 'Dusty Rose', '7A545A', 'CFA7A9'),
    ('OCHRE', 'Ochre', '5E4416', 'C79A3F'), ('CREAM', 'Cream', 'A89C86', 'EAE2D0'),
)}

# ───────── 布光预设 ─────────
# az：绕主体的方位角（0 = 相机方向，负 = 相机左侧，180 = 主体正后方）；dist：水平距离；
# rise：比主体高多少；f：主体处想要的测光光圈（ISO100），自动换算功率。
PRESETS = {
    'THREE': dict(name='Three-Point', lights=[
        dict(label='Key', fixture='AD600PRO', modifier='OCTA90', az=-45, dist=1.5, rise=0.55, f=8.0),
        dict(label='Fill', fixture='B10X', modifier='SB6090', az=50, dist=2.0, rise=0.15, f=4.0),
        dict(label='Rim', fixture='AD200PRO', modifier='STD', grid='G20', az=150, dist=2.0, rise=0.75, f=8.0),
    ], cards=[]),
    'REMBRANDT': dict(name='Rembrandt', lights=[
        dict(label='Key', fixture='D2_1000', modifier='OCTA90', az=-50, dist=1.3, rise=0.75, f=8.0),
    ], cards=[dict(card='WHITE', az=75, dist=0.9)]),
    'BUTTERFLY': dict(name='Butterfly', lights=[
        dict(label='Key', fixture='B10X', modifier='DISH55W', az=0, dist=1.1, rise=0.75, f=8.0),
    ], cards=[]),
    'CLAMSHELL': dict(name='Clamshell', lights=[
        dict(label='Key', fixture='B10X', modifier='OCTA90', az=0, dist=1.1, rise=0.7, f=8.0),
        dict(label='Fill', fixture='A2', modifier='SB6090', az=0, dist=0.9, rise=-0.75, f=4.0, horizontal=True),
    ], cards=[]),
    'SPLIT': dict(name='Split', lights=[
        dict(label='Key', fixture='AD600PRO', modifier='ST30120', az=-90, dist=1.2, rise=0.1, f=8.0),
    ], cards=[dict(card='FLAG6090', az=90, dist=0.9)]),
    'LOOP': dict(name='Loop', lights=[
        dict(label='Key', fixture='AD400PRO', modifier='OCTA120', az=-30, dist=1.5, rise=0.5, f=8.0),
        dict(label='Rim', fixture='AD200PRO', modifier='ST3090', az=140, dist=1.8, rise=0.4, f=5.6),
    ], cards=[dict(card='REF_W', az=60, dist=0.9)]),
    'RIMS': dict(name='Double Rim', lights=[
        dict(label='Key', fixture='AD600PRO', modifier='DISH55W', az=0, dist=1.3, rise=0.7, f=8.0),
        dict(label='Rim L', fixture='AD400PRO', modifier='ST30120', grid='G40', az=-135, dist=1.6, rise=0.1, f=8.0),
        dict(label='Rim R', fixture='AD400PRO', modifier='ST30120', grid='G40', az=135, dist=1.6, rise=0.1, f=8.0),
    ], cards=[]),
    'HIGHKEY': dict(name='High Key', lights=[
        dict(label='Key', fixture='D2_1000', modifier='OCTA150', az=-25, dist=1.8, rise=0.5, f=8.0),
        dict(label='Fill', fixture='D2_500', modifier='UMB_W130', az=30, dist=2.2, rise=0.3, f=5.6),
        dict(label='Background L', fixture='D2_500', modifier='STD', az=-160, dist=1.7, rise=0.0, f=11.0, aim_back=True),
        dict(label='Background R', fixture='D2_500', modifier='STD', az=160, dist=1.7, rise=0.0, f=11.0, aim_back=True),
    ], cards=[]),
    'LOWKEY': dict(name='Low Key', lights=[
        dict(label='Key', fixture='AD600PRO', modifier='ST30120', grid='G40', az=-100, dist=1.1, rise=0.3, f=8.0),
        dict(label='Rim', fixture='AD200PRO', modifier='SNOOT', az=140, dist=1.8, rise=0.7, f=5.6),
    ], cards=[dict(card='FLAG6090', az=-150, dist=1.0)]),
    'PRODUCT': dict(name='Product Top Light', lights=[
        dict(label='Top', fixture='AD600PRO', modifier='SB90120', az=180, dist=1.1, rise=1.1, f=11.0, stand='CSTAND', boom=1.0),
        dict(label='Edge', fixture='AD200PRO', modifier='ST3090', az=-110, dist=0.9, rise=0.1, f=8.0),
    ], cards=[dict(card='CARD_W', az=70, dist=0.6)]),
    'WINDOWGOBO': dict(name='Window Light', lights=[
        dict(label='Sun', fixture='AD600PRO', modifier='PROJECTOR', gobo='WINDOW', az=-55, dist=2.6, rise=0.8, f=11.0, kelvin=4300),
        dict(label='Fill', fixture='B10X', modifier='OCTA120', az=35, dist=2.2, rise=0.2, f=2.8),
    ], cards=[]),
}

# ───────── 模特姿势 ─────────
# 用“肢体朝向”描述（模特自身坐标：+X = 模特左手边，−Y = 正前方，+Z = 上），骨骼名是 MakeHuman 默认骨架。
# 特殊键：head_yaw / head_tilt / spine_lean / spine_twist（度），sit（坐凳子）。
def _arms(lu, ll, ru=None, rl=None):
    ru = ru or (-lu[0], lu[1], lu[2])
    rl = rl or (-ll[0], ll[1], ll[2])
    return {'upperarm01.L': lu, 'lowerarm01.L': ll, 'upperarm01.R': ru, 'lowerarm01.R': rl}


_DOWN_L, _DOWN_LL = (0.2, 0.03, -1.0), (0.1, -0.16, -1.0)
_LEGS = {'upperleg01.L': (0.05, 0.0, -1.0), 'upperleg01.R': (-0.05, 0.0, -1.0)}          # 双脚收拢站直
_CONTRA = {'upperleg01.R': (-0.03, 0.0, -1.0), 'upperleg01.L': (0.07, -0.1, -1.0),       # 重心在右腿，左腿放松前伸
           'lowerleg01.L': (0.03, 0.12, -1.0)}
POSES = {
    'A': ('A-Pose', {}),
    'RELAXED': ('Relaxed', {**_arms(_DOWN_L, _DOWN_LL), **_LEGS}),
    'HIP': ('Hand on Hip', {**_arms((0.62, 0.42, -0.66), (-0.72, -0.5, -0.42), (-0.2, 0.03, -1.0), (-0.1, -0.16, -1.0)),
                            **_CONTRA, 'spine_lean': -4, 'head_yaw': 12}),
    'HIPS': ('Hands on Hips', {**_arms((0.62, 0.42, -0.66), (-0.72, -0.5, -0.42)), **_LEGS}),
    'CROSSED': ('Arms Crossed', {**_arms((0.22, -0.28, -1.0), (-0.95, -0.42, 0.12)), **_CONTRA, 'head_yaw': -8}),
    'POCKETS': ('Hands in Pockets', {**_arms((0.3, 0.22, -1.0), (0.0, -0.42, -1.0)), **_CONTRA}),
    'HAIR': ('Hand to Hair', {**_arms(_DOWN_L, _DOWN_LL, (-0.7, -0.2, 0.55), (0.85, 0.2, 0.5)), **_CONTRA,
                              'head_tilt': 6, 'spine_lean': 3}),
    'THINK': ('Thinking', {**_arms((0.22, -0.18, -1.0), (-0.96, -0.3, 0.02), (-0.2, -0.45, -0.88), (0.28, -0.2, 0.94)),
                           **_LEGS, 'head_tilt': -5}),
    'WALK': ('Walking', {**_arms((0.18, 0.3, -1.0), (0.1, 0.05, -1.0), (-0.18, -0.3, -1.0), (-0.1, -0.5, -0.9)),
                         'upperleg01.L': (0.03, -0.4, -1.0), 'lowerleg01.L': (0.02, 0.05, -1.0),
                         'upperleg01.R': (-0.03, 0.3, -1.0), 'lowerleg01.R': (-0.02, 0.6, -1.0)}),
    'SIT': ('Sitting on Stool', {**_arms((0.24, -0.2, -1.0), (-0.2, -0.85, -0.5)),
                                 'upperleg01.L': (0.12, -1.0, -0.06), 'lowerleg01.L': (0.04, -0.08, -1.0),
                                 'upperleg01.R': (-0.12, -1.0, -0.06), 'lowerleg01.R': (-0.04, -0.08, -1.0),
                                 'foot.L': (0.1, -1.0, -0.3), 'foot.R': (-0.1, -1.0, -0.3), 'sit': True}),
}


# ───────── 相机挡位（1/3 档） ─────────
F_STOPS = [0.95, 1.0, 1.1, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.5, 2.8, 3.2, 3.5, 4.0, 4.5, 5.0, 5.6, 6.3, 7.1, 8.0, 9.0, 10.0,
           11.0, 13.0, 14.0, 16.0, 18.0, 20.0, 22.0, 25.0, 29.0, 32.0, 36.0, 40.0, 45.0, 51.0, 57.0, 64.0]
ISO_STOPS = [50, 64, 80, 100, 125, 160, 200, 250, 320, 400, 500, 640, 800, 1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000,
             6400, 8000, 10000, 12800, 16000, 20000, 25600, 32000, 40000, 51200, 64000, 80000, 102400]
SHUTTER_STOPS = [1, 2, 3, 4, 5, 6, 8, 10, 13, 15, 20, 25, 30, 40, 50, 60, 80, 100, 125, 160, 200, 250, 320, 400, 500, 640,
                 800, 1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000, 6400, 8000]


# ───────── 太阳位置用的城市（纬度、经度、时区小时） ─────────
CITIES = {
    'TORONTO': ('Toronto', 43.65, -79.38, -5), 'VANCOUVER': ('Vancouver', 49.28, -123.12, -8),
    'NEWYORK': ('New York', 40.71, -74.01, -5), 'LOSANGELES': ('Los Angeles', 34.05, -118.24, -8),
    'LONDON': ('London', 51.51, -0.13, 0), 'PARIS': ('Paris', 48.86, 2.35, 1), 'BERLIN': ('Berlin', 52.52, 13.40, 1),
    'BEIJING': ('Beijing', 39.90, 116.40, 8), 'SHANGHAI': ('Shanghai', 31.23, 121.47, 8),
    'HONGKONG': ('Hong Kong', 22.32, 114.17, 8), 'TOKYO': ('Tokyo', 35.68, 139.69, 9), 'SEOUL': ('Seoul', 37.57, 126.98, 9),
    'SYDNEY': ('Sydney', -33.87, 151.21, 10), 'DUBAI': ('Dubai', 25.20, 55.27, 4),
}


# ───────── 有质感的背景布（ambientCG CC0：编号、平铺尺寸米、颜色乘数、粗糙度乘数、去饱和） ─────────
BACKDROP_TEX = {
    'MUSLIN': ('White Muslin', ('Fabric086', 1.2, (1.0, 1.0, 1.0), 1.0)),
    'LINEN': ('Sage Linen', ('Fabric066', 1.0, (1.0, 1.0, 1.0), 1.0)),
    'WOVEN': ('Grey Weave', ('Fabric061', 0.8, (1.0, 1.0, 1.0), 1.0)),
    'KRAFT': ('Kraft Paper', ('Paper006', 1.5, (1.0, 1.0, 1.0), 1.0)),
    'CONCRETE': ('White Concrete', ('Concrete046', 2.0, (1.0, 1.0, 1.0), 1.0)),
    'MARBLE_W': ('White Marble', ('Marble021', 2.0, (1.0, 1.0, 1.0), 1.0)),
    'MARBLE_G': ('Grey Marble', ('Marble012', 2.0, (1.0, 1.0, 1.0), 1.0)),
    'MARBLE_B': ('Black Marble', ('Marble016', 2.0, (1.0, 1.0, 1.0), 1.0)),
    'TRAVERTINE': ('Travertine', ('Travertine009', 2.0, (1.0, 1.0, 1.0), 1.0)),
    'SLATE': ('Slate Rock', ('Rock051', 2.5, (1.0, 1.0, 1.0), 1.0)),
    'ROCK': ('Dark Rock', ('Rock035', 2.5, (1.0, 1.0, 1.0), 1.0)),
}
