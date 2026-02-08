"""
=============================================================================
  CONWAY'S BASE-13 FUNCTION: DEEP DIVE
  Where number representations become secret channels of information
=============================================================================

  John Conway (1937-2020) created a function that does something
  seemingly impossible: it takes EVERY real value on EVERY interval,
  yet has a simple definition. It's nowhere continuous, yet satisfies
  the intermediate value property.

  The trick? He realized that if you write a number in base 13,
  you have 13 symbols to work with — and you can REPURPOSE three of
  them as '+', '-', and '.' to secretly encode a DIFFERENT number
  inside the digit sequence.

  This is the same core insight as Carmack's hack:
    The REPRESENTATION of a number contains exploitable structure.
    Carmack exploited IEEE 754. Conway exploited positional notation.
"""

import math
import random
import struct

SEPARATOR = "=" * 72
SUBSEP = "─" * 72

# =============================================================================
# BASE-13 FUNDAMENTALS
# =============================================================================

# In Conway's scheme, the 13 "digits" are:
#   0, 1, 2, 3, 4, 5, 6, 7, 8, 9, d (decimal), p (plus/+), m (minus/-)
# We use d/p/m to avoid confusion with actual arithmetic symbols.

B13_DIGITS = "0123456789dpm"
#              0123456789 → face value
#              d = 10 (represents '.')
#              p = 11 (represents '+')
#              m = 12 (represents '-')

def int_to_base13(n, num_digits=30):
    """Convert a non-negative integer to base-13 digit list."""
    if n == 0:
        return [0]
    digits = []
    while n > 0:
        digits.append(n % 13)
        n //= 13
    return list(reversed(digits))

def base13_to_int(digits):
    """Convert a list of base-13 digit values back to an integer."""
    result = 0
    for d in digits:
        result = result * 13 + d
    return result

def format_b13(digits):
    """Pretty-print base-13 digits with Conway's symbols."""
    result = ""
    for d in digits:
        if d == 10:
            result += "."    # decimal point symbol
        elif d == 11:
            result += "+"    # plus sign
        elif d == 12:
            result += "−"    # minus sign (Unicode minus for display)
        else:
            result += str(d)
    return result

def format_b13_highlighted(digits):
    """Show base-13 digits with the tail pattern highlighted if found."""
    s = format_b13(digits)
    # Try to find the last occurrence of + or - that starts a valid tail
    tail_start = find_conway_tail(digits)
    if tail_start is None:
        return s + "  → f(x) = 0"

    before = format_b13(digits[:tail_start])
    after = format_b13(digits[tail_start:])
    decoded = decode_conway_tail(digits[tail_start:])
    return f"{before}[{after}]  → f(x) = {decoded}"


# =============================================================================
# THE CONWAY BASE-13 FUNCTION
# =============================================================================

def find_conway_tail(digits):
    """
    Find if a digit sequence ends with a valid Conway pattern.

    A valid tail looks like:
      p x₁x₂...xₙ d y₁y₂...  (encodes +x₁x₂...xₙ.y₁y₂...)
    or
      m x₁x₂...xₙ d y₁y₂...  (encodes -x₁x₂...xₙ.y₁y₂...)

    Where:
      - p (11) = plus sign, m (12) = minus sign
      - d (10) = decimal point
      - All xᵢ and yⱼ are in {0..9}
      - There must be exactly one 'd' after the p/m
      - After the 'd', all remaining digits must be 0-9
    """
    # Scan backwards to find the last p(11) or m(12)
    for start in range(len(digits) - 1, -1, -1):
        if digits[start] in (11, 12):  # p or m
            tail = digits[start:]
            # Check if valid: sign, then digits 0-9, then exactly one d(10),
            # then digits 0-9 to the end
            if len(tail) < 3:  # need at minimum: sign, d, one digit
                continue

            # Everything after the sign must be 0-9 or exactly one d
            rest = tail[1:]
            d_count = rest.count(10)
            p_count = rest.count(11)
            m_count = rest.count(12)

            if d_count == 1 and p_count == 0 and m_count == 0:
                # All non-d digits must be 0-9
                d_pos = rest.index(10)
                if d_pos > 0 and d_pos < len(rest) - 1:  # d not at start or end
                    return start
    return None


def decode_conway_tail(tail):
    """Decode a valid Conway tail into the real number it represents."""
    sign = "+" if tail[0] == 11 else "-"
    rest = tail[1:]
    d_pos = rest.index(10)

    integer_part = "".join(str(d) for d in rest[:d_pos])
    frac_part = "".join(str(d) for d in rest[d_pos + 1:])

    return f"{sign}{integer_part}.{frac_part}"


def conway_f(digits):
    """
    Apply Conway's base-13 function to a digit sequence.

    Returns the decoded real number if the tail is valid, else 0.
    """
    tail_start = find_conway_tail(digits)
    if tail_start is None:
        return 0.0

    tail = digits[tail_start:]
    sign = 1.0 if tail[0] == 11 else -1.0
    rest = tail[1:]
    d_pos = rest.index(10)

    # Reconstruct integer part from positional digits (base-10)
    integer_part = sum(d * (10 ** (d_pos - 1 - i)) for i, d in enumerate(rest[:d_pos]))
    frac_digits = rest[d_pos + 1:]
    # Reconstruct fractional part: each digit is one decimal place deeper
    frac_part = sum(d * (10 ** -(i + 1)) for i, d in enumerate(frac_digits))

    return sign * (integer_part + frac_part)


# =============================================================================
# ENCODING: Creating numbers whose Conway function gives a target value
# =============================================================================

def encode_for_conway(target_value, prefix_digits=None):
    """
    Create a base-13 number whose Conway function evaluates to target_value.

    This is the key constructive insight: you can EMBED any real number
    inside any base-13 representation by appending the right tail.
    """
    if prefix_digits is None:
        prefix_digits = [random.randint(0, 12) for _ in range(5)]

    # Determine sign
    if target_value >= 0:
        sign_digit = 11  # p (+)
        abs_val = target_value
    else:
        sign_digit = 12  # m (-)
        abs_val = abs(target_value)

    # Split into integer and fractional parts
    int_part = int(abs_val)
    frac_part = abs_val - int_part

    # Convert integer part to base-10 digits
    if int_part == 0:
        int_digits = [0]
    else:
        int_digits = []
        temp = int_part
        while temp > 0:
            int_digits.append(temp % 10)
            temp //= 10
        int_digits.reverse()

    # Extract base-10 fractional digits by repeated multiplication
    # (standard algorithm: multiply by 10, take integer part, repeat)
    frac_digits = []
    remainder = frac_part
    for _ in range(10):
        remainder *= 10
        digit = int(remainder)
        frac_digits.append(digit)
        remainder -= digit

    # Build the tail: sign + integer_digits + d + frac_digits
    tail = [sign_digit] + int_digits + [10] + frac_digits

    return prefix_digits + tail


# =============================================================================
# PART 1: Understanding Base-13 Representation
# =============================================================================
def part1_base13_basics():
    print(f"\n{SEPARATOR}")
    print("  PART 1: BASE-13 — WHERE THE STORY BEGINS")
    print(SEPARATOR)

    print("""
    We normally count in base 10, using digits 0–9.
    Computers use base 2 (binary): digits 0 and 1.
    Hexadecimal is base 16: digits 0–9, A–F.

    Base 13 uses 13 symbols. Conway chose:
      0, 1, 2, 3, 4, 5, 6, 7, 8, 9, and three SPECIAL symbols:

        Symbol    Value   Conway's Meaning
        ──────    ─────   ────────────────
          .        10     Decimal point
          +        11     Positive sign
          −        12     Negative sign

    Any integer can be written in base 13. Here's the key:
    some integers, when written in base 13, accidentally LOOK LIKE
    signed decimal numbers!
    """)

    print("  ── Some integers and their base-13 representations ──\n")
    print(f"  {'Integer':>12}  {'Base-13 Digits':>20}  {'Conway Notation':>20}  {'Looks like?':>15}")
    print(f"  {'─'*12}  {'─'*20}  {'─'*20}  {'─'*15}")

    examples = [
        42, 100, 169, 170, 2197,
        # Now some interesting ones that encode things
        # Let's find: +3.14 → sign(11), 3, decimal(10), 1, 4
        # = 11 * 13^4 + 3 * 13^3 + 10 * 13^2 + 1 * 13 + 4
        # = 11*28561 + 3*2197 + 10*169 + 13 + 4
        # = 314171 + 6591 + 1690 + 13 + 4 = 322469
        322469,
        # -1.5 → sign(12), 1, decimal(10), 5
        # = 12*2197 + 1*169 + 10*13 + 5 = 26364 + 169 + 130 + 5 = 26668
        26668,
        # +0.5 → sign(11), 0, decimal(10), 5
        # = 11*2197 + 0 + 10*13 + 5 = 24167 + 130 + 5 = 24302
        24302,
    ]

    for n in examples:
        digits = int_to_base13(n)
        conway = format_b13(digits)
        tail = find_conway_tail(digits)
        if tail is not None:
            decoded = decode_conway_tail(digits[tail:])
            looks = decoded
        else:
            looks = "(nothing)"
        print(f"  {n:>12}  {str(digits):>20}  {conway:>20}  {looks:>15}")

    print("""
    ► The number 322,469 in base 13 is "+3.14" — it ENCODES π (truncated)!
    ► The number 26,668 in base 13 is "−1.50" — it encodes -1.5!
    ► Most numbers encode nothing recognizable → f(x) = 0
    ► But those that do → Conway's function extracts the hidden number!
    """)


# =============================================================================
# PART 2: The Conway Function in Action
# =============================================================================
def part2_conway_function():
    print(f"\n{SEPARATOR}")
    print("  PART 2: CONWAY'S FUNCTION IN ACTION")
    print(SEPARATOR)

    print("""
    Conway's rule is beautifully simple:

    ┌──────────────────────────────────────────────────────────┐
    │  Look at the base-13 expansion of x.                    │
    │  If it ENDS with a pattern like +NNN.NNN or -NNN.NNN    │
    │  (sign, then digits, then decimal, then digits),        │
    │  the function OUTPUTS that encoded number.              │
    │  Otherwise, output 0.                                   │
    └──────────────────────────────────────────────────────────┘

    The genius: ANYTHING can precede the tail. It's like a message
    hidden at the end of a transmission — the junk at the start
    doesn't matter; only the tail is decoded.
    """)

    print("  ── Examples: applying f(x) to various base-13 sequences ──\n")

    test_cases = [
        # (base13_digits, description)
        ([8, 11, 3, 10, 1, 4], "Junk, then +3.14"),
        ([5, 5, 5, 12, 1, 10, 2, 3], "Junk, then -1.23"),
        ([11, 0, 10, 5], "Bare +0.5"),
        ([9, 11, 0, 7, 12, 10, 3, 11, 4, 2, 10, 0], "Multiple signs: last valid tail wins"),
        ([3, 6, 9, 2, 7], "No sign/decimal pattern"),
        ([11, 10, 5], "Sign then decimal immediately → +.5 (no int part before dot?)"),
        ([1, 2, 3, 4, 5, 6, 7, 8, 9], "All regular digits, no pattern"),
        ([11, 3, 1, 4, 1, 5, 10, 9, 2, 6, 5, 3], "+31415.92653 (π × 10000)"),
        ([0, 0, 12, 2, 7, 1, 8, 10, 2, 8, 1, 8], "Leading zeros, then −2718.2818 (−e×1000)"),
    ]

    for digits, desc in test_cases:
        result = format_b13_highlighted(digits)
        print(f"  {desc}")
        print(f"    Base-13: {format_b13(digits)}")
        print(f"    Result:  {result}")
        value = conway_f(digits)
        print(f"    f(x) =   {value}")
        print()

    print("""
    ► The function scans from the END, looking for the last valid
      encoding. Everything before it is irrelevant noise.
    ► This means the SAME target value can be encoded infinitely
      many ways — just change the prefix!
    """)


# =============================================================================
# PART 3: The Impossible Property — Hitting Every Value in Every Interval
# =============================================================================
def part3_impossible_property():
    print(f"\n{SEPARATOR}")
    print("  PART 3: THE IMPOSSIBLE PROPERTY")
    print("  Every real value is hit in every interval")
    print(SEPARATOR)

    print("""
    Here's the mind-bending theorem:

    ┌──────────────────────────────────────────────────────────┐
    │  For ANY interval (a, b), no matter how tiny, and ANY   │
    │  target value r, there EXISTS a number c in (a,b) such  │
    │  that f(c) = r.                                         │
    └──────────────────────────────────────────────────────────┘

    The proof is CONSTRUCTIVE — we can actually BUILD such a c:

    1. Pick any number c in (a, b)
    2. Write c in base 13
    3. Find a position far enough along that changing the tail
       won't push c outside (a, b)
    4. Replace the tail with the encoding of r
    5. The resulting c' is still in (a, b), and f(c') = r  ∎

    Let's demonstrate this:
    """)

    def demonstrate_embedding(interval_start, interval_end, target, label):
        """Show how to embed any target value into any interval."""
        midpoint = (interval_start + interval_end) / 2
        width = interval_end - interval_start

        # How many base-13 digits do we need to fix to stay in the interval?
        # Each digit narrows the range by factor of 13
        digits_needed = math.ceil(math.log(1.0 / width, 13)) + 3

        # Get the base-13 expansion of the midpoint (as a large integer scaled up)
        scale = 13 ** digits_needed
        scaled = int(midpoint * scale)
        prefix = int_to_base13(max(scaled, 0))

        # Encode the target into a tail
        if target >= 0:
            sign_d = 11
        else:
            sign_d = 12

        abs_target = abs(target)
        int_part = int(abs_target)
        frac_part = abs_target - int_part

        int_digits = []
        if int_part == 0:
            int_digits = [0]
        else:
            temp = int_part
            while temp > 0:
                int_digits.append(temp % 10)
                temp //= 10
            int_digits.reverse()

        frac_digits = []
        rem = frac_part
        for _ in range(6):
            rem *= 10
            d = int(rem)
            frac_digits.append(d)
            rem -= d

        tail = [sign_d] + int_digits + [10] + frac_digits

        # The full number
        full_digits = prefix + tail

        print(f"  {label}")
        print(f"    Interval: ({interval_start}, {interval_end})  width = {width}")
        print(f"    Target:   f(c) = {target}")
        print(f"    Built:    {format_b13(prefix)}  ‖  {format_b13(tail)}")
        print(f"                prefix (stays in interval)  ‖  tail (encodes {target})")
        decoded = conway_f(full_digits)
        print(f"    Verify:   f(constructed number) = {decoded}")
        print()

    demonstrate_embedding(0.0, 1.0, 3.14159, "π in the unit interval [0,1]")
    demonstrate_embedding(0.0, 1.0, -42.0, "-42 in the unit interval [0,1]")
    demonstrate_embedding(0.5, 0.500001, 999.999, "999.999 in a TINY interval near 0.5")
    demonstrate_embedding(0.0, 0.000001, 1000000.0, "One million in a MICROSCOPIC interval near 0")

    print("""
    ► No matter how small the interval, we can encode ANY number in it.
    ► This means the function's graph is DENSE in the entire plane R².
    ► For any point (x, y) in the plane, there's a number arbitrarily
      close to x whose function value is arbitrarily close to y.
    ► Yet the function is completely well-defined and deterministic!
    """)


# =============================================================================
# PART 4: The Carmack–Conway Connection
# =============================================================================
def part4_carmack_conway():
    print(f"\n{SEPARATOR}")
    print("  PART 4: THE CARMACK–CONWAY CONNECTION")
    print("  Same insight, different universes")
    print(SEPARATOR)

    print("""
    At first glance, Carmack's hack and Conway's function seem
    completely unrelated. One is a game engine optimization; the other
    is an abstract math counterexample. But they share the same
    deep insight:

    ┌──────────────────────────────────────────────────────────┐
    │  CARMACK: IEEE 754 bits aren't just a float — they're   │
    │  simultaneously a logarithmic integer encoding.         │
    │  Read the bits differently → extract hidden structure.  │
    │                                                         │
    │  CONWAY: Base-13 digits aren't just a number — they're  │
    │  simultaneously a channel that can carry a signed        │
    │  decimal. Read the digits differently → extract a       │
    │  hidden number.                                         │
    └──────────────────────────────────────────────────────────┘

    Both exploit DUAL INTERPRETATIONS of the same data.

    Let's see this duality in action with a concrete parallel:
    """)

    # Carmack: reinterpret float bits as integer
    print("  ── Carmack's Dual Reading ──")
    x = 2.0
    packed = struct.pack('>f', x)
    as_int = struct.unpack('>i', packed)[0]
    bits = ''.join(f'{b:08b}' for b in packed)
    print(f"    The float {x}")
    print(f"    Bit pattern:  {bits}")
    print(f"    As a float:   {x}")
    print(f"    As an integer: {as_int:,}")
    print(f"    As a log₂(x): ≈ {(as_int - 0x3F800000) / 0x00800000:.4f}")
    print(f"    Actual log₂({x}): {math.log2(x):.4f}")

    # Conway: reinterpret base-13 digits as decimal
    print(f"\n  ── Conway's Dual Reading ──")
    n = 322469
    digits = int_to_base13(n)
    print(f"    The integer {n:,}")
    print(f"    Base-13 digits: {digits}")
    print(f"    As base 13: {format_b13(digits)}")
    print(f"    Conway reads: +3.14 (looks like a signed decimal!)")
    print(f"    f({n}) = {conway_f(digits)}")

    print("""
    ► Carmack: one bit pattern, two meanings (float AND log-integer)
    ► Conway:  one digit sequence, two meanings (base-13 AND signed decimal)

    Both show that REPRESENTATION IS NOT NEUTRAL —
    it carries structure that can be repurposed.
    """)


# =============================================================================
# PART 5: Practical Implications — Encoding, Steganography, and Beyond
# =============================================================================
def part5_practical():
    print(f"\n{SEPARATOR}")
    print("  PART 5: PRACTICAL IMPLICATIONS")
    print("  What happens when you apply Conway's idea to real systems")
    print(SEPARATOR)

    # --- Steganographic Encoding ---
    print("""
    ── Application 1: STEGANOGRAPHIC ENCODING ──

    Conway's function hides a real number inside another number's
    representation. This is literally STEGANOGRAPHY — hiding messages
    inside innocent-looking data.

    Modern application: embed a message inside a sequence of
    "random-looking" values (sensor readings, pixel values, etc.)
    by controlling their least-significant base-13 digits.
    """)

    message = "HELLO"
    print(f"    Secret message: {message}")
    print(f"    Step 1: Convert to numbers: {[ord(c) for c in message]}")

    # Encode each character as a Conway-style tail in a "random" number
    random.seed(42)  # reproducible
    encoded_numbers = []
    for ch in message:
        code = ord(ch)
        # Create a random-looking prefix + Conway tail encoding the char code
        prefix = [random.randint(0, 9) for _ in range(4)]
        tail = [11, 0, 10] + [int(d) for d in str(code)]  # +0.XXX where XXX is char code
        full = prefix + tail
        encoded_numbers.append(full)

    print(f"    Step 2: Embed in base-13 sequences:")
    for i, (ch, digits) in enumerate(zip(message, encoded_numbers)):
        val = conway_f(digits)
        b13_int = base13_to_int(digits)
        print(f"      '{ch}' → integer {b13_int:>10,} → base13: {format_b13(digits):>20} → f(x) = {val}")

    print(f"    Step 3: Decode — Apply Conway's function to each:")
    decoded = ""
    for digits in encoded_numbers:
        val = conway_f(digits)
        # The encoding put char code after "0." so we read the digits directly
        tail_start = find_conway_tail(digits)
        tail = digits[tail_start:]
        # Extract digits after the decimal point (d=10)
        rest = tail[1:]  # skip sign
        d_pos = rest.index(10)
        frac_digits = rest[d_pos + 1:]
        char_code = int("".join(str(d) for d in frac_digits))
        decoded += chr(char_code)
    print(f"      Recovered: {decoded}")

    print("""
    ► An observer sees a list of ordinary integers.
    ► Apply Conway's function → the hidden message appears!
    ► The prefix is random → many different integers encode the same message.
    """)

    # --- Multi-Base Encoding ---
    print("""
    ── Application 2: MIXED-RADIX DATA PACKING ──

    Conway's function uses base 13 to embed base-10 data.
    This generalizes: use a LARGER base to embed a smaller one.

    Real-world example: URLs use base-64 to embed binary data
    (Base64 encoding). Same principle — oversize your alphabet
    to carry extra information.
    """)

    print("    Base-13 has 13 symbols but only needs 10 for base-10 digits.")
    print("    The 3 extra symbols (d, p, m) carry STRUCTURAL information.")
    print("    This is 3/13 ≈ 23% overhead for the control channel.")
    print()
    overhead_examples = [
        ("Conway", 13, 10, 3),
        ("Base64", 64, 256, 0),
        ("Hex", 16, 256, 0),
        ("ASCII", 128, 95, 33),
        ("Unicode", 1114112, 100000, 1014112),
    ]
    print(f"    {'System':>12} {'Alphabet':>10} {'Data symbols':>14} {'Control':>10} {'Overhead':>10}")
    print(f"    {'─'*12} {'─'*10} {'─'*14} {'─'*10} {'─'*10}")
    for name, total, data, control in overhead_examples:
        overhead = control / total * 100 if total > 0 else 0
        print(f"    {name:>12} {total:>10,} {data:>14,} {control:>10,} {overhead:>9.1f}%")

    print("""
    ► Every encoding system trades alphabet size for expressiveness.
    ► Conway showed that even 3 extra symbols (23% overhead) are enough
      to embed ARBITRARY precision numbers — an entire real number line!
    """)

    # --- Self-Locating Strings ---
    print("""
    ── Application 3: SELF-REFERENTIAL ENCODING ──

    Conway's construction is related to "self-locating" patterns —
    data that describes its own position or value.

    Similar ideas appear in:
    • DNA: codons (3-base sequences) encode amino acids, with
      START/STOP codons acting like Conway's +/- and . markers
    • Networking: packet headers embedded in the data stream,
      delineating where messages begin and end
    • File formats: magic numbers (like 0x89PNG) that identify
      file types by their byte patterns
    """)

    file_sigs = [
        ("PDF",    "25 50 44 46", "%PDF"),
        ("PNG",    "89 50 4E 47", "\\x89PNG"),
        ("JPEG",   "FF D8 FF E0", "ÿØÿà"),
        ("GIF",    "47 49 46 38", "GIF8"),
        ("ZIP",    "50 4B 03 04", "PK.."),
        ("ELF",    "7F 45 4C 46", "\\x7fELF"),
        ("Java",   "CA FE BA BE", "Êþº¾"),
    ]

    print(f"    {'Format':>8} {'Hex Signature':>14} {'As Text':>12}  How this is like Conway")
    print(f"    {'─'*8} {'─'*14} {'─'*12}  {'─'*35}")
    for fmt, hex_sig, text in file_sigs:
        print(f"    {fmt:>8} {hex_sig:>14} {text:>12}  Marker bytes → specific interpretation")

    print("""
    ► In each case, specific byte patterns SWITCH THE INTERPRETATION
      of everything that follows — just like Conway's +/- and .
    ► The file itself doesn't change. What changes is HOW you read it.
    ► Carmack: reinterpret float bits as integer. Conway: reinterpret
      base-13 as decimal. PNG: reinterpret bytes as pixel data.
      SAME meta-principle.
    """)


# =============================================================================
# PART 6: Generalized Conway: Base-N Functions and Encoding Capacity
# =============================================================================
def part6_generalized():
    print(f"\n{SEPARATOR}")
    print("  PART 6: BEYOND BASE 13 — GENERALIZED CONWAY FUNCTIONS")
    print("  What happens with other bases?")
    print(SEPARATOR)

    print("""
    Conway chose base 13 specifically: 10 data digits + 3 control symbols.
    But the construction works for ANY base ≥ 12 (need 10 digits + sign + decimal).

    The question: how does the BASE affect the function's properties?
    """)

    print("  ── Encoding Density vs. Base Size ──\n")
    print("  To encode a decimal with N significant digits, how many")
    print("  base-B digits do you need in the tail?\n")

    print(f"    {'Base':>6} {'Digits for':>12} {'Digits for':>12} {'Digits for':>12} {'Info':>10}")
    print(f"    {'':>6} {'3 dec digits':>12} {'6 dec digits':>12} {'10 dec digs':>12} {'bits/digit':>10}")
    print(f"    {'─'*6} {'─'*12} {'─'*12} {'─'*12} {'─'*10}")

    for base in [12, 13, 16, 20, 36, 64, 100, 256]:
        # For N decimal digits, we need the tail: sign + N_int + decimal + N_frac
        # But in what base-B? The tail itself uses 10 symbols (0-9 + controls)
        # The overhead comes from the base conversion efficiency
        bits_per_digit = math.log2(base)
        bits_per_decimal = math.log2(10)
        # For K decimal digits, need K * log(10)/log(B) base-B digits, plus ~2 for sign+decimal
        d3 = math.ceil(3 * bits_per_decimal / bits_per_digit) + 2
        d6 = math.ceil(6 * bits_per_decimal / bits_per_digit) + 2
        d10 = math.ceil(10 * bits_per_decimal / bits_per_digit) + 2
        print(f"    {base:>6} {d3:>12} {d6:>12} {d10:>12} {bits_per_digit:>10.3f}")

    print("""
    ► Higher bases = more efficient encoding (fewer digits for same precision)
    ► But higher bases also mean each "digit" carries more bits
    ► Base 256 is just BYTES — and now we've reinvented file formats!

    In a sense, every file format is a Conway function:
      A byte stream is a number in base 256.
      Special byte patterns (headers, markers) switch interpretation.
      The data after the markers is "decoded" into the intended content.
    """)

    # Show the progression
    print("  ── The Progression from Conway to Modern Computing ──\n")

    progression = [
        ("Base 13", "±, .", "Embed decimals in tridecimal", "Counterexample in analysis"),
        ("Base 16", "Headers", "Embed data in hex streams", "Intel HEX format"),
        ("Base 64", "+, /, =", "Embed binary in text", "Email attachments, URLs"),
        ("Base 128", "Control chars", "Embed meaning in ASCII", "Terminal protocols"),
        ("Base 256", "Magic bytes", "Embed structure in byte streams", "Every file format ever"),
    ]

    for base, markers, what, example in progression:
        print(f"    {base:>10} │ Markers: {markers:>15} │ {what}")
        print(f"    {'':>10} │ {'':>15}   │ Example: {example}")
        print(f"    {'─'*10}─┼─{'─'*15}───┼─{'─'*40}")


# =============================================================================
# PART 7: A Working "Conway Engine" — Interactive Encoder/Decoder
# =============================================================================
def part7_engine():
    print(f"\n{SEPARATOR}")
    print("  PART 7: A WORKING CONWAY ENGINE")
    print("  Encode, decode, and manipulate numbers through base-13")
    print(SEPARATOR)

    print("""
    Let's build a practical demonstration: encode several famous
    constants and messages, then decode them. Think of this as
    a primitive "file format" based on Conway's construction.
    """)

    # Encode famous constants
    targets = [
        (3.14159265, "π"),
        (2.71828182, "e"),
        (1.41421356, "√2"),
        (1.61803398, "φ (golden ratio)"),
        (0.69314718, "ln(2)"),
        (-273.15,    "Absolute zero (°C)"),
        (299792458,  "Speed of light (m/s)"),
        (42.0,       "Answer to everything"),
    ]

    print(f"\n  ── Encoding Famous Constants ──\n")
    random.seed(2026)

    for target, name in targets:
        prefix = [random.randint(0, 9) for _ in range(3)]
        encoded = encode_for_conway(target, prefix)
        decoded = conway_f(encoded)
        integer_form = base13_to_int(encoded)

        print(f"  {name:>25}  = {target}")
        print(f"    {'Base-13:':>10} {format_b13(encoded)}")
        print(f"    {'Integer:':>10} {integer_form:,}")
        print(f"    {'Decoded:':>10} {decoded}")
        print()

    # Multiple embeddings of the same value
    print(f"  ── One Value, Many Disguises ──")
    print(f"  π encoded with different random prefixes:\n")

    for i in range(5):
        prefix = [random.randint(0, 12) for _ in range(4 + i)]
        encoded = encode_for_conway(3.14159, prefix)
        integer_form = base13_to_int(encoded)
        decoded = conway_f(encoded)
        print(f"    {format_b13(encoded):>40} → integer {integer_form:>15,} → f(x) = {decoded}")

    print("""
    ► Same decoded value (π), completely different integers!
    ► Like a one-time pad: the prefix is the "key", the tail is the "message"
    ► This is a one-way function: given the decoded value, you can't
      recover the original integer (infinitely many map to the same value)
    """)


# =============================================================================
# PART 8: Conway Meets Carmack — A Unified View
# =============================================================================
def part8_unified():
    print(f"\n{SEPARATOR}")
    print("  PART 8: THE UNIFIED VIEW")
    print("  Three paradigms, one principle")
    print(SEPARATOR)

    print("""
    We've now seen the SAME fundamental idea expressed three ways:

    ═══════════════════════════════════════════════════════════════════
    PARADIGM 1: CARMACK (Bit-Level Reinterpretation)
    ───────────────────────────────────────────────────────────────────
    Medium:     32-bit IEEE 754 float
    Dual view:  Float value ←→ Logarithmic integer
    Exploit:    Integer arithmetic on float bits ≈ log-space math
    Result:     x^(-0.5) in ~4 operations instead of ~40
    Magic:      0x5f3759df (encodes the bias correction)

    ═══════════════════════════════════════════════════════════════════
    PARADIGM 2: CONWAY (Digit-Level Reinterpretation)
    ───────────────────────────────────────────────────────────────────
    Medium:     Base-13 digit sequence
    Dual view:  Tridecimal number ←→ Signed decimal encoding
    Exploit:    Three "extra" symbols carry structural meaning
    Result:     A function that hits every value in every interval
    Magic:      The symbols +, −, . (repurposed digit positions)

    ═══════════════════════════════════════════════════════════════════
    PARADIGM 3: THE FILE FORMAT (Byte-Level Reinterpretation)
    ───────────────────────────────────────────────────────────────────
    Medium:     Byte stream (base-256 number)
    Dual view:  Raw bytes ←→ Structured document (image, audio, etc.)
    Exploit:    Magic bytes and headers switch interpretation mode
    Result:     The entire digital world (files, protocols, formats)
    Magic:      %PDF, \\x89PNG, PK.. (format-identifying markers)

    ═══════════════════════════════════════════════════════════════════

    The common core:

    ┌──────────────────────────────────────────────────────────────┐
    │  DATA = REPRESENTATION + INTERPRETATION                      │
    │                                                              │
    │  The same data, interpreted differently, yields different    │
    │  meanings. The art is in finding interpretations that are    │
    │  SIMULTANEOUSLY valid and COMPUTATIONALLY useful.            │
    └──────────────────────────────────────────────────────────────┘

    Carmack saw that a float's bits ARE a logarithm.
    Conway saw that a number's digits CAN BE a signed decimal.
    Berners-Lee saw that a byte stream CAN BE a hypertext document.

    Each one looked at the same raw material — numbers — and SAW
    a second meaning that was always there, waiting to be exploited.
    """)


# =============================================================================
# PART 9: What This Teaches Us About Computation
# =============================================================================
def part9_lessons():
    print(f"\n{SEPARATOR}")
    print("  PART 9: WHAT THIS TEACHES US ABOUT COMPUTATION")
    print(SEPARATOR)

    print("""
    Conway's base-13 function seems like pure mathematical curiosity.
    But it illuminates deep truths about how information works:

    ── LESSON 1: Information Density is a Choice ──

    A base-13 number carries log₂(13) ≈ 3.7 bits per digit.
    A base-10 decimal carries log₂(10) ≈ 3.3 bits per digit.
    The 0.4-bit difference is the "hidden channel" Conway exploits.

    In the real world: your WiFi signal carries data in the same
    electromagnetic spectrum as radio, TV, and microwaves. The
    difference is INTERPRETATION, not medium.

    ── LESSON 2: Nowhere Continuous Can Still Be Useful ──

    Conway's function is discontinuous EVERYWHERE — the mathematical
    equivalent of pure chaos. Yet it perfectly preserves the
    intermediate value property.

    Real-world parallel: hash functions are "discontinuous" (tiny
    input changes → completely different outputs), yet they perfectly
    preserve the property of uniform distribution. Chaos by design.

    ── LESSON 3: The Observer Creates the Pattern ──

    The base-13 expansion of almost every number looks like random
    noise. But Conway DEFINED a way of looking that finds hidden
    messages in the noise. The messages were "always there" — in
    the same sense that every book is "contained" in the digits of π.

    Real-world parallel: Machine learning does exactly this —
    finds patterns in data that are "always there" but invisible
    until you define the right lens (model) to decode them.

    ── LESSON 4: Carmack's Real Contribution ──

    The fast inverse square root wasn't clever because it was fast.
    It was clever because Carmack (and the unknown original author)
    SAW that IEEE 754 wasn't just a convention — it was a TOOL.

    Conway saw the same thing about positional notation.
    Shannon saw it about electrical circuits (Boolean algebra).
    Turing saw it about symbol manipulation (computation itself).

    The lesson isn't any specific trick. The lesson is:

    ┌──────────────────────────────────────────────────────────┐
    │  Look at what you're given — really look — and ask:     │
    │  "What ELSE does this represent?"                        │
    └──────────────────────────────────────────────────────────┘
    """)


# =============================================================================
# RUN
# =============================================================================
if __name__ == "__main__":
    print("\n" + "█" * 72)
    print("█  CONWAY'S BASE-13 FUNCTION: DEEP DIVE                              █")
    print("█  From mathematical curiosity to the nature of representation        █")
    print("█" * 72)

    part1_base13_basics()
    part2_conway_function()
    part3_impossible_property()
    part4_carmack_conway()
    part5_practical()
    part6_generalized()
    part7_engine()
    part8_unified()
    part9_lessons()
