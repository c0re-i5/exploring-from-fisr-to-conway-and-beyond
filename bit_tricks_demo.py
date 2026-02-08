"""
=============================================================================
  BIT TRICKS DEEP DIVE
  Clever techniques that exploit how computers represent numbers
=============================================================================

The Fast Inverse Square Root is just the tip of the iceberg.
The core insight — "the way computers store numbers IS math you can exploit" —
applies everywhere. Let's explore.
"""

import struct
import math
import ctypes

# ── Helper: see the raw bits of a float ──────────────────────────────────────
def float_bits(f):
    """Show the actual 1s and 0s that represent a float in memory."""
    packed = struct.pack('>f', f)
    bits = ''.join(f'{b:08b}' for b in packed)
    sign = bits[0]
    exponent = bits[1:9]
    mantissa = bits[9:]
    return f"{sign} | {exponent} | {mantissa}"

def float_to_int(f):
    """Reinterpret a float's raw bits as an integer (the Carmack trick)."""
    return struct.unpack('>i', struct.pack('>f', f))[0]

def int_to_float(i):
    """Reinterpret an integer's bits back as a float."""
    return struct.unpack('>f', struct.pack('>i', i))[0]

SEPARATOR = "=" * 72

# =============================================================================
# PART 1: SEEING THE MATRIX — How Floats Actually Look in Memory
# =============================================================================
def part1_seeing_the_matrix():
    print(f"\n{SEPARATOR}")
    print("  PART 1: SEEING THE MATRIX")
    print("  What floats actually look like inside your computer")
    print(SEPARATOR)

    print("""
    Every float is stored as 32 bits, split into three fields:

    [S] [EEEEEEEE] [MMMMMMMMMMMMMMMMMMMMMMM]
     ↑       ↑                  ↑
    sign  exponent(8)      mantissa(23)

    The value = (-1)^S × 1.MMMM × 2^(EEEE - 127)

    This is basically SCIENTIFIC NOTATION in binary!
    And that's the key insight Carmack exploited.
    """)

    examples = [1.0, 2.0, 0.5, 10.0, 100.0, 0.1, -3.14]
    print(f"  {'Value':>10}  {'Sign | Exponent | Mantissa':^38}  {'As Integer':>12}")
    print(f"  {'─'*10}  {'─'*38}  {'─'*12}")
    for val in examples:
        bits = float_bits(val)
        as_int = float_to_int(val)
        print(f"  {val:>10.4f}  {bits}  {as_int:>12,}")

    print("""
    ► Notice how 1.0, 2.0, 4.0 differ only in the exponent bits!
    ► The integer view increases roughly LOGARITHMICALLY with the float value.
      That's the "cheat code" — integer ops on these bits ≈ log-space math.
    """)

# =============================================================================
# PART 2: THE CARMACK TRICK FAMILY — Arbitrary Powers Via Bit Hacking
# =============================================================================
def part2_power_hacks():
    print(f"\n{SEPARATOR}")
    print("  PART 2: THE CARMACK TRICK GENERALIZED")
    print("  Computing ANY power of a number with integer tricks")
    print(SEPARATOR)

    print("""
    Carmack computed x^(-0.5). But the same trick works for ANY power:

    To compute x^p:
      1. Read the float bits as an integer:  i
      2. Do: i = (int)(p * (i - 0x3F800000)) + 0x3F800000
      3. Read the integer bits back as a float

    That's it. ONE multiply, ONE subtract, ONE add → approximate x^p.
    """)

    def fast_power(x, p):
        """Approximate x^p using IEEE 754 bit manipulation.

        0x3F800000 is float(1.0) as an integer. Subtracting it extracts the
        log-proportional part of the exponent, which we scale by p, then
        shift back. Same principle as Carmack's 0x5f3759df trick.
        """
        i = float_to_int(x)
        i = int(p * (i - 0x3F800000)) + 0x3F800000
        i = max(0x00800000, min(0x7F000000, i))  # clamp to valid float range
        return int_to_float(i)

    powers = [0.5, 2.0, 3.0, -1.0, -0.5, 1/3]
    labels = ["√x", "x²", "x³", "1/x", "1/√x", "∛x"]

    test_values = [4.0, 9.0, 16.0, 25.0, 100.0]

    for p, label in zip(powers, labels):
        print(f"\n  ── {label}  (x^{p}) ──")
        print(f"  {'x':>8}  {'Bit Trick':>12}  {'Exact':>12}  {'Error':>8}")
        print(f"  {'─'*8}  {'─'*12}  {'─'*12}  {'─'*8}")
        for x in test_values:
            approx = fast_power(x, p)
            exact = x ** p
            err = abs(approx - exact) / exact * 100
            print(f"  {x:>8.1f}  {approx:>12.4f}  {exact:>12.4f}  {err:>7.2f}%")

    print("""
    ► These are RAW approximations — no Newton's method refinement yet!
    ► Add one Newton step and most drop below 1% error.
    ► The "magic" is that this replaces sqrt(), pow(), division —
      operations that used to cost 20-80 CPU cycles — with ~3 integer ops.
    """)

# =============================================================================
# PART 3: INTEGER BIT TRICKS — No Floats Needed
# =============================================================================
def part3_integer_tricks():
    print(f"\n{SEPARATOR}")
    print("  PART 3: PURE INTEGER BIT TRICKS")
    print("  Clever things you can do with &, |, ^, ~, <<, >>")
    print(SEPARATOR)

    # --- Power of 2 check ---
    print("\n  ── Is it a power of 2? ──")
    print("  The trick: (n & (n-1)) == 0")
    print("  Why: a power of 2 has exactly ONE bit set (e.g., 8 = 00001000)")
    print("        n-1 flips that bit and all below (7 = 00000111)")
    print("        AND them → 0. No other number does this!\n")

    for n in [1, 2, 3, 4, 7, 8, 15, 16, 255, 256, 1000, 1024]:
        is_pow2 = (n & (n - 1)) == 0 and n > 0
        bits = f"{n:016b}"
        marker = " ← power of 2!" if is_pow2 else ""
        print(f"    {n:>5} = {bits}  →  {is_pow2}{marker}")

    # --- Swap without temp variable ---
    print("\n  ── XOR Swap (no temporary variable!) ──")
    print("  Uses the fact that XOR is its own inverse: a ^ b ^ b = a\n")
    a, b = 42, 137
    print(f"    Before: a={a}, b={b}")
    a ^= b; b ^= a; a ^= b
    print(f"    After:  a={a}, b={b}  (swapped using only XOR!)")

    # --- Absolute value without branching ---
    print("\n  ── Branchless Absolute Value ──")
    print("  Normal: if x < 0 then -x   (CPU must PREDICT the branch)")
    print("  Trick:  mask = x >> 31; result = (x ^ mask) - mask")
    print("  Why: arithmetic right-shift fills with the sign bit,")
    print("       creating a mask of all-0s (positive) or all-1s (negative)\n")

    for x in [5, -5, 0, -2147483647, 100, -100]:
        # Simulate 32-bit signed
        x32 = ctypes.c_int32(x).value
        mask = x32 >> 31
        result = (x32 ^ mask) - mask
        print(f"    abs({x:>12}) = {result:>12}   (mask = {mask:>2})")

    # --- Count set bits (Kernighan's method) ---
    print("\n  ── Counting 1-bits (Brian Kernighan's trick) ──")
    print("  Instead of checking all 32 bits, only loop for each SET bit:")
    print("  While n ≠ 0: n = n & (n-1), count++")
    print("  The trick: n & (n-1) always removes the LOWEST set bit!\n")

    for n in [0, 1, 7, 255, 1023, 0xDEADBEEF]:
        count = 0
        temp = n
        steps = []
        while temp:
            steps.append(f"{temp:>10} ({temp:032b})")
            temp &= (temp - 1)
            count += 1
        builtin = bin(n).count('1')
        print(f"    0x{n:08X} ({n:>10}) → {count} bits set  (verify: {builtin})")

    # --- Round up to next power of 2 ---
    print("\n  ── Round Up to Next Power of 2 ──")
    print("  Smears the highest set bit downward, then adds 1:\n")

    def next_pow2(n):
        """Round up to the next power of 2 by smearing the highest bit rightward."""
        n -= 1          # handle exact powers of 2
        n |= n >> 1     # smear top bit down by 1, 2, 4, 8, 16 positions
        n |= n >> 2     # after all shifts, all bits below the original
        n |= n >> 4     # highest bit are set (e.g. 0b10000 → 0b11111)
        n |= n >> 8
        n |= n >> 16
        return n + 1    # adding 1 to all-ones gives the next power of 2

    for n in [3, 5, 7, 9, 100, 1000, 1023, 1025]:
        result = next_pow2(n)
        print(f"    {n:>6} → {result:>6}  (2^{int(math.log2(result))})")

# =============================================================================
# PART 4: BRANCHLESS PROGRAMMING — Eliminating "if" Statements
# =============================================================================
def part4_branchless():
    print(f"\n{SEPARATOR}")
    print("  PART 4: BRANCHLESS PROGRAMMING")
    print("  Why 'if' statements can be secretly expensive")
    print(SEPARATOR)

    print("""
    Modern CPUs try to PREDICT which way an if/else will go.
    When they guess wrong → pipeline flush → 15-20 cycles wasted.

    For unpredictable branches (like sorting random data), eliminating
    the branch entirely with arithmetic can be 2-5× faster.
    """)

    # --- Branchless min/max ---
    print("  ── Branchless Min & Max ──")
    print("  Normal: min(a,b) = a if a < b else b")
    print("  Trick:  min(a,b) = b ^ ((a^b) & -(a < b))")
    print("  How: (a < b) is 0 or 1. Negate it: 0x00000000 or 0xFFFFFFFF.")
    print("       Use that as a mask to select between a and b.\n")

    def bl_min(a, b):
        """Branchless minimum using arithmetic right-shift as a conditional mask.

        (a - b) >> 31 is all-ones if a < b (negative), all-zeros otherwise.
        ANDing with (a - b) gives either (a - b) or 0, selecting the smaller.
        """
        return b + ((a - b) & ((a - b) >> 31))

    def bl_max(a, b):
        """Branchless maximum — same trick as bl_min, inverted."""
        return a - ((a - b) & ((a - b) >> 31))

    pairs = [(3, 7), (10, 2), (5, 5), (-3, 4), (100, -50)]
    print(f"  {'a':>6} {'b':>6}  {'bl_min':>8} {'bl_max':>8}  {'min()':>6} {'max()':>6}")
    print(f"  {'─'*6} {'─'*6}  {'─'*8} {'─'*8}  {'─'*6} {'─'*6}")
    for a, b in pairs:
        print(f"  {a:>6} {b:>6}  {bl_min(a,b):>8} {bl_max(a,b):>8}  {min(a,b):>6} {max(a,b):>6}")

    # --- Branchless clamp ---
    print("\n  ── Branchless Clamp (keep value between lo and hi) ──\n")
    def bl_clamp(x, lo, hi):
        # clamp to lo..hi without any if statements
        x = bl_max(x, lo)
        x = bl_min(x, hi)
        return x

    for x in [-10, 0, 5, 50, 100, 200, 255, 300]:
        result = bl_clamp(x, 0, 255)
        print(f"    clamp({x:>4}, 0, 255) = {result}")

    # --- Conditional set/clear bits ---
    print("""
    ► Game engines use these everywhere:
      - Clamping color channels (0-255) without branches
      - Collision flag manipulation
      - State machine transitions
      - Parallel processing where branches cause "warp divergence" on GPUs
    """)

# =============================================================================
# PART 5: MORTON CODES — Interleaving Bits for 2D/3D Spatial Tricks
# =============================================================================
def part5_morton_codes():
    print(f"\n{SEPARATOR}")
    print("  PART 5: MORTON CODES (Z-ORDER CURVES)")
    print("  Turning 2D coordinates into 1D with bit interleaving")
    print(SEPARATOR)

    print("""
    Problem: You have a 2D grid (like pixels, game tiles, or database points).
    You need to store them in a 1D list (memory is 1D).

    Normal approach: index = y * width + x  (row-major order)
    → Nearby 2D points may be FAR apart in memory.

    Morton code: INTERLEAVE the bits of x and y:
      x = 5  → 0 1 0 1
      y = 3  → 0 0 1 1
      Morton → 00 10 01 11  = 0b00100111 = 39

    This preserves 2D locality in 1D — nearby points stay nearby!
    Used in: texture mapping, databases, octrees, GPU memory layout.
    """)

    def spread_bits(x):
        """Spread the bits of x apart, inserting 0s between each bit.

        Uses a cascade of shift-and-mask steps that progressively spread
        bits apart by powers of 2. The masks isolate alternating groups
        of bits at each stage (8, 4, 2, 1), doubling the spacing each time.
        e.g. 0b1111 → 0b01010101
        """
        x &= 0x0000FFFF
        x = (x | (x << 8)) & 0x00FF00FF   # spread by 8
        x = (x | (x << 4)) & 0x0F0F0F0F   # spread by 4
        x = (x | (x << 2)) & 0x33333333   # spread by 2
        x = (x | (x << 1)) & 0x55555555   # spread by 1
        return x

    def morton_encode(x, y):
        return spread_bits(x) | (spread_bits(y) << 1)

    print("  ── Morton encoding for a 4×4 grid ──\n")
    print("  (x,y) → Morton code → visit order:\n")
    grid = {}
    for y in range(4):
        for x in range(4):
            m = morton_encode(x, y)
            grid[(x, y)] = m

    # Print as grid
    print("       x=0   x=1   x=2   x=3")
    for y in range(4):
        row = f"  y={y}  "
        for x in range(4):
            row += f" [{grid[(x,y)]:>3}] "
        print(row)

    # Show the Z-pattern
    ordered = sorted(grid.items(), key=lambda kv: kv[1])
    print(f"\n  Visit order (following the Z-curve):")
    path = " → ".join(f"({x},{y})" for (x,y), m in ordered[:8])
    print(f"  {path} → ...")

    print("""
    ► The path traces a Z-shaped pattern (hence "Z-order curve")
    ► Used by GPUs for texture memory layout — accessing nearby texels
      hits the cache because they're nearby in memory too
    ► Databases like Amazon DynamoDB use Morton codes for spatial indexing
    ► All done with just bit shifts and ORs — no multiplication needed!
    """)

# =============================================================================
# PART 6: HASH TRICKS — Fast Fingerprinting with Bit Mixing
# =============================================================================
def part6_hash_tricks():
    print(f"\n{SEPARATOR}")
    print("  PART 6: BIT-MIXING HASH FUNCTIONS")
    print("  Turning patterns into chaos with shifts and multiplies")
    print(SEPARATOR)

    print("""
    A hash function scrambles input into unpredictable output.
    The best ones use carefully chosen "magic multipliers" that
    spread bit patterns evenly — similar spirit to Carmack's constant.
    """)

    # --- Murmur-style hash finalizer ---
    def murmur_mix(h):
        """The finalizer from MurmurHash3 (Austin Appleby).

        3 shifts + 2 multiplies. The magic constants 0x85EBCA6B and
        0xC2B2AE35 were found by optimization to maximize avalanche
        (each input bit affects ~50% of output bits).
        """
        h ^= h >> 16
        h = (h * 0x85EBCA6B) & 0xFFFFFFFF
        h ^= h >> 13
        h = (h * 0xC2B2AE35) & 0xFFFFFFFF
        h ^= h >> 16
        return h

    print("  ── Murmur Hash Mixer ──")
    print("  Input → scrambled output (notice how similar inputs → wildly different outputs)\n")
    print(f"  {'Input':>12} {'Output (hex)':>14}  {'Output (binary)':>34}")
    print(f"  {'─'*12} {'─'*14}  {'─'*34}")
    for x in [0, 1, 2, 3, 100, 101, 1000, 1001, 0xDEAD, 0xBEEF]:
        h = murmur_mix(x)
        print(f"  {x:>12} {h:>14} (0x{h:08X})  {h:032b}")

    # --- Fibonacci hashing ---
    print("""
    ── Fibonacci Hashing ──
    Uses the golden ratio: φ = (1+√5)/2 ≈ 1.618...
    The key: φ has the property that multiplying sequential integers
    by it spreads them MAXIMALLY apart (modulo 1).

    In integer form: multiply by 2^32/φ ≈ 2654435769 (0x9E3779B9)
    """)

    GOLDEN = 0x9E3779B9
    TABLE_SIZE = 16  # power of 2
    SHIFT = 32 - 4   # log2(16) = 4

    slots = [[] for _ in range(TABLE_SIZE)]
    print(f"  Distributing keys 0-15 into {TABLE_SIZE} hash table slots:\n")
    print(f"  {'Key':>5} {'Key × φ (hex)':>16} {'Slot':>6}")
    print(f"  {'─'*5} {'─'*16} {'─'*6}")
    for key in range(16):
        product = (key * GOLDEN) & 0xFFFFFFFF
        slot = product >> SHIFT
        slots[slot].append(key)
        print(f"  {key:>5} 0x{product:08X}       {slot:>4}")

    collisions = sum(1 for s in slots if len(s) > 1)
    print(f"\n  Collisions: {collisions}  (perfect distribution = 0)")
    print("""
    ► 0x9E3779B9 is the integer cousin of Carmack's 0x5f3759df —
      a magic constant derived from mathematical analysis.
    ► This is how modern hash tables (Python dicts, Rust HashMaps)
      distribute keys efficiently.
    """)

# =============================================================================
# PART 7: SWAR — SIMD Within A Register
# =============================================================================
def part7_swar():
    print(f"\n{SEPARATOR}")
    print("  PART 7: SWAR — Processing Multiple Values in One Integer")
    print("  Cramming parallelism into a single CPU register")
    print(SEPARATOR)

    print("""
    SWAR = "SIMD Within A Register"
    Idea: pack multiple small values into one 32/64-bit integer,
    then process them ALL with a single operation.

    Example: A pixel is 4 bytes: [A][R][G][B] packed into one 32-bit int.
    We can manipulate all 4 color channels simultaneously!
    """)

    def pack_argb(a, r, g, b):
        return (a << 24) | (r << 16) | (g << 8) | b

    def unpack_argb(pixel):
        return (pixel >> 24) & 0xFF, (pixel >> 16) & 0xFF, (pixel >> 8) & 0xFF, pixel & 0xFF

    def show_pixel(label, pixel):
        a, r, g, b = unpack_argb(pixel)
        print(f"    {label:>20}: A={a:>3} R={r:>3} G={g:>3} B={b:>3}  (0x{pixel:08X})")

    pixel = pack_argb(255, 200, 100, 50)
    print("\n  ── Fast Alpha Blending (50%) ──")
    print("  Averaging two colors — normally 4 separate operations.")
    print("  With SWAR: just 1 shift + 1 mask + 1 add!\n")

    pixel_a = pack_argb(255, 200, 100, 50)
    pixel_b = pack_argb(255, 50, 150, 250)

    show_pixel("Pixel A", pixel_a)
    show_pixel("Pixel B", pixel_b)

    # The trick: average without overflow by shifting first, masking, then adding
    # 0xFEFEFEFE clears the LSB of each byte channel (A, R, G, B) so that
    # shifting right by 1 divides each channel independently without carries
    # bleeding between channels.
    MASK = 0xFEFEFEFE
    blended = ((pixel_a & MASK) >> 1) + ((pixel_b & MASK) >> 1)
    show_pixel("50% blend (SWAR)", blended)

    # Verify with per-channel
    a1, r1, g1, b1 = unpack_argb(pixel_a)
    a2, r2, g2, b2 = unpack_argb(pixel_b)
    exact = pack_argb((a1+a2)//2, (r1+r2)//2, (g1+g2)//2, (b1+b2)//2)
    show_pixel("50% blend (exact)", exact)

    # --- Brightness adjustment ---
    print("\n  ── Fast Brightness Halving ──")
    print("  Halve every channel at once: one shift, one mask.\n")
    bright = pack_argb(255, 200, 100, 50)
    # 0x7F7F7F7F masks out the top bit of each byte after shift, preventing
    # the alpha channel's bit from contaminating the red channel, etc.
    dimmed = (bright >> 1) & 0x7F7F7F7F
    show_pixel("Original", bright)
    show_pixel("Half brightness", dimmed)

    # --- Detect if any byte is zero (null terminator search) ---
    print("""
    ── Has-Zero-Byte Trick ──
    Finding if ANY byte in a 32-bit word is zero:
      hasZero = ((v - 0x01010101) & ~v & 0x80808080) != 0

    This checks ALL 4 BYTES IN PARALLEL with just 3 operations!
    Used by: strlen(), memchr(), and every string search function.
    """)

    def has_zero_byte(v):
        """Check if any of the 4 bytes in a 32-bit word is zero — in parallel.

        Subtracting 0x01010101 causes a borrow from the high bit of any zero
        byte. ANDing with ~v and 0x80808080 isolates only those borrow signals,
        filtering out false positives from non-zero bytes.
        """
        return ((v - 0x01010101) & ~v & 0x80808080) != 0

    test_words = [
        (0x48454C4C, "HELL"),
        (0x48454C00, "HEL\\0"),
        (0x00454C4C, "\\0ELL"),
        (0x48450043, "HE\\0C"),
        (0xFFFFFFFF, "all 0xFF"),
        (0x01010101, "all 0x01"),
    ]
    print(f"  {'Word':>12} {'Contains':>10} {'Has zero byte?':>16}")
    print(f"  {'─'*12} {'─'*10} {'─'*16}")
    for word, desc in test_words:
        result = has_zero_byte(word)
        print(f"  0x{word:08X} {desc:>10} {'YES' if result else 'no':>16}")

    print("""
    ► Without this trick, you'd check each byte separately (4× slower)
    ► The C standard library's strlen() has used this since the 1980s
    ► Same principle works with 64-bit registers (8 bytes at once!)
    """)

# =============================================================================
# PART 8: DE BRUIJN SEQUENCES — Finding Bit Positions with Multiplication
# =============================================================================
def part8_debruijn():
    print(f"\n{SEPARATOR}")
    print("  PART 8: DE BRUIJN SEQUENCES")
    print("  Finding which bit is set using a magic multiplication")
    print(SEPARATOR)

    print("""
    Problem: given a power of 2 (a number with exactly one bit set),
    which BIT POSITION is it?  (e.g., 8 = bit 3, 256 = bit 8)

    Normal way: loop through all 32 bit positions → slow.

    De Bruijn trick: multiply by a magic number, look up in a table.
    ONE multiply + ONE table lookup = answer. Constant time!

    The magic number 0x077CB531 is a "De Bruijn sequence" — a cyclic
    sequence where every possible 5-bit pattern appears exactly once.
    """)

    # De Bruijn lookup table
    DE_BRUIJN = 0x077CB531
    TABLE = [0] * 32
    for i in range(32):
        # Multiplying a single-bit value by the De Bruijn constant shifts a
        # unique 5-bit window to the top of the 32-bit word. >> 27 extracts
        # those top 5 bits as an index (0-31), giving each bit position a
        # unique table slot.
        TABLE[((1 << i) * DE_BRUIJN >> 27) & 0x1F] = i

    def find_bit_position(v):
        """Find the position of the lowest set bit using De Bruijn."""
        # Isolate lowest bit
        v = v & (-v)
        # Multiply by De Bruijn constant and lookup
        index = ((v * DE_BRUIJN) >> 27) & 0x1F
        return TABLE[index]

    print(f"\n  De Bruijn constant: 0x{DE_BRUIJN:08X}")
    print(f"\n  {'Value':>12} {'Binary':>34} {'Bit Position':>14}")
    print(f"  {'─'*12} {'─'*34} {'─'*14}")

    for i in [0, 1, 2, 3, 4, 7, 8, 15, 16, 31]:
        v = 1 << i
        pos = find_bit_position(v)
        print(f"  {v:>12} {v:>034b} {pos:>14}")

    print("""
    ► Used in chess engines to find piece positions on a 64-bit board
    ► Used in memory allocators to find free blocks
    ► The De Bruijn sequence is from combinatorial mathematics (1946!)
      applied to computer science — math meeting engineering, just
      like Carmack's constant.
    """)

# =============================================================================
# PART 9: THE PHILOSOPHY — Why These All Share a Common Thread
# =============================================================================
def part9_philosophy():
    print(f"\n{SEPARATOR}")
    print("  CONCLUSION: THE COMMON THREAD")
    print(SEPARATOR)
    print("""
    Every trick we've seen shares the same fundamental insight:

    ┌──────────────────────────────────────────────────────────┐
    │  The way computers represent data is not arbitrary —     │
    │  it has mathematical structure that can be exploited.    │
    └──────────────────────────────────────────────────────────┘

    • IEEE 754 floats → approximate log encoding → Carmack's trick
    • Powers of 2    → single bit set         → n & (n-1)
    • Sign bit       → arithmetic shift mask  → branchless code
    • Bit interleave → space-filling curves   → Morton codes
    • Golden ratio   → maximal spread         → Fibonacci hashing
    • Byte packing   → SWAR parallelism       → color blending
    • De Bruijn      → combinatorial math     → bit position lookup

    These aren't just "hacks" — they're examples of SEEING THROUGH
    the abstraction to the mathematical reality underneath.

    Carmack didn't invent IEEE 754. But he SAW that its bit layout
    was a logarithm in disguise, and he USED that insight. That's
    the real lesson: the most powerful optimizations come from
    understanding your medium at the deepest level.

    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
    ░  "Loaded questions are the best questions." — John Carmack ░
    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
    """)

# =============================================================================
# RUN EVERYTHING
# =============================================================================
if __name__ == "__main__":
    print("\n" + "█" * 72)
    print("█  BIT TRICKS DEEP DIVE                                              █")
    print("█  From Carmack's Inverse Square Root to Modern Bit Hacking          █")
    print("█" * 72)

    part1_seeing_the_matrix()
    part2_power_hacks()
    part3_integer_tricks()
    part4_branchless()
    part5_morton_codes()
    part6_hash_tricks()
    part7_swar()
    part8_debruijn()
    part9_philosophy()
