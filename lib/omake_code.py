"""The code changes for Espgaluda II: Omake training and its Multiplier setting.

  patch_default(image) -> patched image of default.xex (the launcher)
  patch_dat162(image)  -> patched image of dat162.xex (the Omake game module)

An image is the unpacked XEX, file offset = address - base. Every changed place is checked against the value
the game shipped with; new code and data go in the zero padding after .text (executable and readable).

Launcher:
  1. Training mode list: a new 5-entry list (the original four + Omake last, so saved cursors keep their
     meaning). The count is set to 5 when Omake is unlocked (the game's own check, 82091520), else 4.
  2. Training confirm switch: kind 6 (Omake) starts mode 0x11, which the game already supports.
  3. Training screen header: mode 0x11 gets "( Omake! )", drawn by the ( Arcade ) block.
  4. Training screen, mode 0x11 only: row 10 is "Multiplier" (0-99999) in place of "Over Level". The value
     is word +0x20 of the training settings block (0x40 bytes per mode, zero-filled and saved by the game,
     +0x20 used by nothing). Omake never raises the over level (its timer, player task +0xC2, is only ever
     zeroed there), so the setting (+0x34) is kept at 0.
Omake module (dat162.xex):
  5. The multiplier (888D5970) starts at that value instead of 0 in training: at the stage start reset, and
     again when the fast-forward to the chosen area ends.
"""
import struct


def begin(image, base, cave_start, cave_end):
    global img, orig, edits, pos, BASE, CAVE, CAVE_END
    BASE, CAVE, CAVE_END = base, cave_start, cave_end
    img, orig, edits, pos = bytearray(image), bytes(image), [], cave_start


def finish():
    """only the intended words changed"""
    chg = {i for i in range(0, len(img), 4) if img[i:i + 4] != orig[i:i + 4]}
    ok = {(a - BASE + k) & ~3 for a, n in edits for k in range(n)}
    assert chg <= ok and len(img) == len(orig), 'unexpected change'
    return bytes(img)


W = lambda a: struct.unpack_from('>I', img, a - BASE)[0]

def put(a, data):
    img[a - BASE:a - BASE + len(data)] = data
    edits.append((a, len(data)))

def word(a, old, new):
    assert W(a) == old, 'site %08X holds %08X, expected %08X' % (a, W(a), old)
    put(a, struct.pack('>I', new))

# ---- a very small assembler: only the instructions used below
def b(a, t, lk=0):
    d = t - a; assert -0x2000000 <= d < 0x2000000 and not d & 3
    return 0x48000000 | (d & 0x3FFFFFC) | lk
def bc(a, t, bo, bi):
    d = t - a; assert -0x8000 <= d < 0x8000
    return 0x40000000 | bo << 21 | bi << 16 | (d & 0xFFFC)
beq6 = lambda a, t: bc(a, t, 12, 26)
bgt6 = lambda a, t: bc(a, t, 12, 25)
bne6 = lambda a, t: bc(a, t, 4, 26)
D = lambda op, rt, ra, d: op << 26 | rt << 21 | ra << 16 | (d & 0xFFFF)
li = lambda rt, v: D(14, rt, 0, v)
lis = lambda rt, v: D(15, rt, 0, v)
addi = lambda rt, ra, v: D(14, rt, ra, v)
lwz = lambda rt, d, ra: D(32, rt, ra, d)
stw = lambda rs, d, ra: D(36, rs, ra, d)
stwu = lambda rs, d, ra: D(37, rs, ra, d)
std = lambda rs, d, ra: 62 << 26 | rs << 21 | ra << 16 | (d & 0xFFFC)
ld = lambda rt, d, ra: 58 << 26 | rt << 21 | ra << 16 | (d & 0xFFFC)
cmpwi6 = lambda ra, v: 11 << 26 | 6 << 23 | ra << 16 | (v & 0xFFFF)
cmplwi6 = lambda ra, v: 10 << 26 | 6 << 23 | ra << 16 | (v & 0xFFFF)
MFLR12, MTLR12 = 0x7D8802A6, 0x7D8803A6
ha = lambda a: ((a + 0x8000) >> 16) & 0xFFFF
lo = lambda a: a & 0xFFFF

def cave(fn):
    """fn(start) -> list of callables(addr) or words"""
    global pos
    a = pos; ws = []
    for i, x in enumerate(fn(a)):
        ws.append(x(a + 4 * i) if callable(x) else x)
    data = struct.pack('>%dI' % len(ws), *ws)
    assert a + len(data) <= CAVE_END and not any(img[a - BASE:a - BASE + len(data)]), 'cave not free'
    put(a, data); pos = (a + len(data) + 15) & ~15
    return a, len(ws)


OMAKE, FIELD, MAXV = 0x11, 0x20, 99999
cmpw6 = lambda ra, rb: 31 << 26 | 6 << 23 | ra << 16 | rb << 11
cmplw6 = lambda ra, rb: cmpw6(ra, rb) | 32 << 1
ori = lambda ra, rs, v: D(24, rs, ra, v)
mr = lambda ra, rs: 31 << 26 | rs << 21 | ra << 16 | rs << 11 | 444 << 1
add = lambda rt, ra, rb: 31 << 26 | rt << 21 | ra << 16 | rb << 11 | 266 << 1
mulli = lambda rt, ra, v: D(7, rt, ra, v)
andi_ = lambda ra, rs, v: D(28, rs, ra, v)
BO = {'beq': (12, 26), 'bne': (4, 26), 'blt': (12, 24), 'bge': (4, 24), 'bgt': (12, 25), 'ble': (4, 25), 'beq0': (12, 2)}
def asm(*items):
    """words, 'label:' strings, (branch, target) with target = label or address -> word list for cave()"""
    # a conditional branch to an address is out of bc range from here: inverted skip + b
    ex = []
    for x in items:
        if isinstance(x, tuple) and x[0] in BO and not isinstance(x[1], str): ex += [('skip', x[0]), ('b', x[1])]
        else: ex.append(x)
    items = ex; lab = {}; n = 0
    for x in items:
        if isinstance(x, str): lab[x[:-1]] = n
        else: n += 1
    def gen(a):
        t = lambda v: a + 4 * lab[v] if isinstance(v, str) else v
        out = []
        for x in items:
            if isinstance(x, str): continue
            if isinstance(x, tuple):
                k, v = x
                out.append((lambda p, v=v: bc(p, p + 8, BO[v][0] ^ 8, BO[v][1])) if k == 'skip'
                           else (lambda p, v=v: b(p, t(v))) if k == 'b' else (lambda p, v=v: b(p, t(v), 1)) if k == 'bl'
                           else (lambda p, k=k, v=v: bc(p, t(v), *BO[k])))
            else: out.append(x)
        return out
    return gen
def data(d):
    global pos
    a = pos; assert not any(img[a - BASE:a - BASE + len(d)]); put(a, d); pos = (a + len(d) + 15) & ~15
    return a
def string(t): return data(t.encode('cp932') + b'\0')
def code(nm, *items):
    return cave(asm(*items))[0]
max_ = lambda r: [lis(r, 1), ori(r, r, MAXV - 0x10000)]


def patch_default(image):
    begin(image, 0x82000000, 0x8237BE00, 0x82380000)
    # ---- data
    LIST, COUNT = 0x828CEF38, 0x828CEF3C         # table entry 1 (Training) {ptr, count}
    old = struct.unpack_from('>12I', img, 0x828CEEB4 - BASE)
    assert old == (0, 0x2B, 0x1B, 1, 0x28, 0x17, 4, 0x29, 0x0D, 5, 0x2A, 0x17) and W(LIST) == 0x828CEEB4 and W(COUNT) == 4
    play = struct.unpack_from('>21I', img, 0x828CEE60 - BASE)
    omake = play[15:18]; assert omake == (6, 0x34, 0x13)     # Omake's entry in the Play list
    newlist, _ = cave(lambda a: list(old + omake))
    label = b'        ( Omake! )        '
    arc = 0x8200D098 - BASE; assert img[arc:arc + 27] == b'        ( Arcade )        \0' and len(label) == 26
    labelva = string(label.decode())

    # ---- 1. list
    word(LIST, 0x828CEEB4, newlist)
    fill, nfill = cave(lambda a: [
        MFLR12, stw(12, -8, 1), stwu(1, -0x70, 1), std(3, 0x50, 1),
        lambda p: b(p, 0x82091520, 1),           # r3 = Omake unlocked
        cmplwi6(3, 0),
        li(10, 4),
        lambda p: beq6(p, p + 8),
        li(10, 5),
        lis(11, ha(COUNT)), stw(10, lo(COUNT), 11),
        li(4, 1), ld(3, 0x50, 1),
        addi(1, 1, 0x70), lwz(12, -8, 1), MTLR12,
        lambda p: b(p, 0x820C9F20)])             # the list filler returns to the handler
    word(0x820CD0E4, b(0x820CD0E4, 0x820C9F20, 1), b(0x820CD0E4, fill, 1))

    # ---- 2. confirm
    conf, nconf = cave(lambda a: [
        cmplwi6(11, 6),
        lambda p: beq6(p, a + 16),
        cmplwi6(11, 5),
        lambda p: b(p, 0x820CD1D0),
        lambda p: b(p, 0x82092320, 1),           # confirm sound, as in every other case
        li(10, 0x11),
        lambda p: b(p, 0x820CD22C)])
    word(0x820CD1CC, cmplwi6(11, 5), b(0x820CD1CC, conf))

    # ---- 3. header: r11 = mode - 13, cr6 = compare with 3
    hdr, nhdr = cave(lambda a: [
        lambda p: bgt6(p, a + 8),
        lambda p: b(p, 0x820D3604),
        cmplwi6(11, 0x11 - 13),
        lambda p: bne6(p, a + 20),
        lambda p: b(p, 0x820D361C),              # the ( Arcade ) block
        lambda p: b(p, 0x820D3D4C)])
    word(0x820D3600, bgt6(0x820D3600, 0x820D3D4C), b(0x820D3600, hdr))
    txt, ntxt = cave(lambda a: [
        lwz(12, 0x1188, 29),
        cmplwi6(12, 0x11),
        addi(25, 11, -0x2F68),
        lambda p: bne6(p, a + 24),
        lis(25, ha(labelva)), addi(25, 25, lo(labelva)),
        lambda p: b(p, 0x820D3744)])
    word(0x820D3740, addi(25, 11, -0x2F68), b(0x820D3740, txt))

    # ---- 4. Multiplier row
    # row and help tables
    ROWS, HELP = 0x8200C9B8, 0x8200CE18
    row = list(struct.unpack_from('>56I', img, ROWS - BASE))
    o = row[42] - BASE; assert img[o:o + 26] == b'10. Over Level           \0' and row[41] == 330
    row[42] = string('10. Multiplier           ')
    rows = data(struct.pack('>56I', *row))
    h5 = struct.unpack_from('>5I', img, HELP + 5 * 20 - BASE)
    helpent = data(struct.pack('>5I', string('スコア倍率を設定します。'), h5[1], string('-10000'), string('+10000'), h5[4]))
    a = code('row table', ('beq', 0x820D349C), cmpwi6(10, OMAKE), ('bne', 0x820D34A0), lis(20, ha(rows)), addi(20, 20, lo(rows)), ('b', 0x820D34A0))
    word(0x820D3498, bne6(0x820D3498, 0x820D34A0), b(0x820D3498, a))
    a = code('help', ('beq', 0x820D55D0), cmpwi6(4, OMAKE), ('bne', 0x820D55D4), cmpwi6(10, 9), ('bne', 0x820D55D4),
             lis(11, ha(helpent)), addi(11, 11, lo(helpent)), ('b', 0x820D55D4))
    word(0x820D55CC, bne6(0x820D55CC, 0x820D55D4), b(0x820D55CC, a))

    # value: the game's own Kinkai number drawing (820D4DE0-820D4EDC), with row 10's glow and the new field
    blk = []
    for p in range(0x820D4DE0, 0x820D4EE0, 4):
        w = W(p)
        if w >> 26 == 18:
            d = (w & 0x3FFFFFC) - (w & 0x2000000) * 2; blk.append(('bl' if w & 1 else 'b', p + d))
        elif w == D(48, 1, 29, 0x10EC): blk.append(D(48, 1, 29, 0x10FC))
        elif w & 0xFC00FFFF == D(32, 0, 0, 0x2C): blk.append(w & 0xFFFF0000 | FIELD)
        else: blk.append(w)
    assert sum(W(0x820D4DE0 + 4 * i) != x for i, x in enumerate(blk) if not isinstance(x, tuple)) == 4 and sum(isinstance(x, tuple) for x in blk) == 6
    a = code('value', lwz(11, 0x1188, 29), lwz(10, 0x1094, 29), cmpwi6(11, OMAKE), ('bne', 0x820D523C),
             li(11, 0), stw(11, 0x34, 10),                    # no over level in Omake
             *max_(9), lwz(8, FIELD, 10), cmplw6(8, 9), ('ble', 'ok'), stw(11, FIELD, 10), 'ok:', *blk)
    word(0x820D4370, 0x820D523C, a)

    # buttons: r31 = screen, r4 = step (d-pad / stick tables leave the stick step in r4, 0 = d-pad)
    adj = code('adjust', lwz(11, 0x1094, 31), lwz(9, FIELD, 11), *max_(10), cmplw6(9, 10), ('ble', 'ok'), li(9, 0), 'ok:',
               cmpwi6(4, 0), ('blt', 'neg'),
               cmpw6(9, 10), ('bne', 'up'), li(5, 0), ('b', 'store'),
               'up:', add(5, 9, 4), cmpw6(5, 10), ('ble', 'store'), mr(5, 10), ('b', 'store'),
               'neg:', cmpwi6(9, 0), ('bne', 'down'), mr(5, 10), ('b', 'store'),
               'down:', cmpw6(9, 10), ('bne', 'sub'), addi(9, 9, 1),        # 99999 steps down to round numbers
               'sub:', add(5, 9, 4), cmpwi6(5, 0), ('bge', 'store'), li(5, 0),
               'store:', stw(5, FIELD, 11), ('bl', 0x82092348), li(3, 1), ('bl', 0x82092170), ('b', 0x820D6B84))
    def held(nm, table, orig, mask, step):                     # left / right, repeats while held
        word(table, orig, code(nm, lwz(11, 0x1188, 31), cmpwi6(11, OMAKE), ('bne', orig),
            andi_(11, 26, mask), ('beq0', 0x820D66F4),
            cmpwi6(4, 0), mulli(4, 4, 100), ('bne', adj), li(4, step), ('b', adj)))
    def press(nm, table, orig, step):                          # A / X
        word(table, orig, code(nm, lwz(11, 0x1188, 31), cmpwi6(11, OMAKE), ('bne', orig), li(4, step), ('b', adj)))
    held('left', 0x820D5B28, 0x820D5DA0, 0x44, -100)
    held('right', 0x820D5E80, 0x820D60EC, 0x88, 100)
    press('A', 0x820D61C8, 0x820D6340, 10000)
    press('X', 0x820D64A0, 0x820D661C, -10000)
    return finish()


def patch_dat162(image):
    begin(image, 0x88000000, 0x88156400, 0x88160000)
    # ---- 5. Omake module
    SET, MULT = 0x888D417C, 0x888D5970                          # training settings pointer (0 outside training), multiplier
    start = lambda rv, rp: [li(rv, 0), lis(rp, ha(SET)), lwz(rp, lo(SET), rp), cmplwi6(rp, 0), ('beq', 'set'),
                            lwz(rv, FIELD, rp), *max_(rp), cmplw6(rv, rp), ('ble', 'set'), li(rv, 0), 'set:']
    a = code('stage start', *start(10, 11), stw(10, 0x17C8, 3), ('b', 0x88059468))
    word(0x88059464, stw(31, 0x17C8, 3), b(0x88059464, a))
    a = code('area reached', stw(11, 0x4188, 25), *start(9, 8), lis(8, ha(MULT)), stw(9, lo(MULT), 8), ('b', 0x88056008))
    word(0x88056004, stw(11, 0x4188, 25), b(0x88056004, a))
    return finish()
