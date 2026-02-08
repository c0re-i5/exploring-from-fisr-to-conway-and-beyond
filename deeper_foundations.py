"""
=============================================================================
  THE DEEPER FOUNDATIONS
  How representation tricks underpin error correction, information theory,
  cryptography, and distributed systems
=============================================================================

  We've seen Carmack exploit IEEE 754, Conway exploit base-13, and built
  practical tools from bit tricks. Now we go deeper: these same ideas
  are the foundation of how computers PROTECT data, COMPRESS it,
  ENCRYPT it, and DISTRIBUTE it.

  This is the invisible infrastructure of the digital world.
"""

import bisect
import math
import random
import time
import hashlib
from collections import Counter

SEPARATOR = "=" * 72

# =============================================================================
#  CHAPTER 1: HAMMING CODES
#  Error correction through cleverly positioned parity bits
# =============================================================================
def chapter1_hamming():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 1: HAMMING CODES")
    print("  Detecting AND correcting errors with bit position tricks")
    print(SEPARATOR)

    print("""
    In 1950, Richard Hamming was frustrated that his programs on
    punch cards kept failing due to single-bit errors. He asked:

      "Can we arrange EXTRA bits so that when an error occurs,
       the error's POSITION is automatically revealed?"

    His answer was a masterpiece of the same principle we've been
    studying: exploit the STRUCTURE of bit positions.

    The key insight: place parity bits at positions that are
    POWERS OF 2 (1, 2, 4, 8, 16...). Each parity bit "covers"
    all data positions whose binary representation has a 1 in
    that parity bit's position.

    ┌─────────────────────────────────────────────────────┐
    │  Position:      1  2  3  4  5  6  7  8  9 10 11    │
    │  Binary:      001 010 011 100 101 110 111 ...       │
    │                                                     │
    │  Parity bit 1 (001): covers positions with bit 0 set│
    │    → 1, 3, 5, 7, 9, 11...                           │
    │  Parity bit 2 (010): covers positions with bit 1 set│
    │    → 2, 3, 6, 7, 10, 11...                          │
    │  Parity bit 4 (100): covers positions with bit 2 set│
    │    → 4, 5, 6, 7, 12, 13...                          │
    │                                                     │
    │  If bit 5 flips, parity checks 1 and 4 fail.        │
    │  Failed checks: 1 + 4 = 5. The error is at bit 5!   │
    └─────────────────────────────────────────────────────┘

    This is EXACTLY the same trick as De Bruijn sequences:
    the binary representation of the position IS the error syndrome.
    """)

    def is_power_of_2(n):
        return n > 0 and (n & (n - 1)) == 0  # bit trick!

    def hamming_encode(data_bits):
        """Encode data bits with Hamming parity bits."""
        # Calculate number of parity bits needed
        # 2^r >= m + r + 1 where m = data bits
        m = len(data_bits)
        r = 0
        while (1 << r) < m + r + 1:
            r += 1

        # Create codeword with empty parity positions
        n = m + r
        codeword = [0] * (n + 1)  # 1-indexed

        # Place data bits in non-power-of-2 positions
        data_idx = 0
        for i in range(1, n + 1):
            if not is_power_of_2(i):
                codeword[i] = data_bits[data_idx]
                data_idx += 1

        # Calculate parity bits
        for p in range(r):
            parity_pos = 1 << p
            parity = 0
            for i in range(1, n + 1):
                if i & parity_pos:  # bit trick: check if position covered
                    parity ^= codeword[i]
            codeword[parity_pos] = parity

        return codeword[1:]  # return 0-indexed

    def hamming_decode(received):
        """Decode and correct single-bit errors."""
        n = len(received)
        codeword = [0] + list(received)  # 1-indexed

        # Calculate syndrome
        r = 0
        while (1 << r) <= n:
            r += 1

        syndrome = 0
        for p in range(r):
            parity_pos = 1 << p
            parity = 0
            for i in range(1, n + 1):
                if i & parity_pos:
                    parity ^= codeword[i]
            if parity:
                syndrome |= parity_pos  # bit trick: build position from checks

        # If syndrome != 0, there's an error at position 'syndrome'
        error_pos = syndrome
        if error_pos > 0 and error_pos <= n:
            codeword[error_pos] ^= 1  # flip the error bit

        # Extract data bits
        data = []
        for i in range(1, n + 1):
            if not is_power_of_2(i):
                data.append(codeword[i])

        return data, error_pos

    # ── Demo ──
    print("  ── Encoding the nibble 1011 ──\n")
    data = [1, 0, 1, 1]
    encoded = hamming_encode(data)

    # Show which positions are parity vs data
    n = len(encoded)
    print(f"    Data: {data}")
    print(f"    Encoded ({n} bits): {encoded}\n")

    print(f"    {'Pos':>5} {'Value':>7} {'Type':>10} {'Covers (binary)':>20}")
    print(f"    {'─'*5} {'─'*7} {'─'*10} {'─'*20}")
    for i in range(n):
        pos = i + 1
        val = encoded[i]
        if is_power_of_2(pos):
            ptype = "PARITY"
            covers = [j for j in range(1, n+1) if j & pos]
            print(f"    {pos:>5} {val:>7} {ptype:>10} {covers}")
        else:
            ptype = "data"
            print(f"    {pos:>5} {val:>7} {ptype:>10}")

    # Simulate errors and correction
    print(f"\n  ── Error Detection & Correction ──\n")

    for error_pos in [0, 3, 5, 7]:
        corrupted = list(encoded)
        if error_pos > 0:
            corrupted[error_pos - 1] ^= 1  # flip a bit

        corrected, detected = hamming_decode(corrupted)
        status = "✓ No error" if detected == 0 else f"✗ Error at bit {detected}, corrected!"

        print(f"    Flip bit {error_pos if error_pos else 'none':>4}: "
              f"received={corrupted}  syndrome={detected:>2}  "
              f"data={corrected}  {status}")

    # ── Real-world demonstration: protect a byte ──
    print(f"\n  ── Protecting a full byte: ASCII 'A' = 01000001 ──\n")
    ascii_A = [0, 1, 0, 0, 0, 0, 0, 1]
    encoded_A = hamming_encode(ascii_A)
    print(f"    Original:  {ascii_A} ({len(ascii_A)} bits)")
    print(f"    Protected: {encoded_A} ({len(encoded_A)} bits)")
    print(f"    Overhead:  {len(encoded_A) - len(ascii_A)} extra bits "
          f"({(len(encoded_A)-len(ascii_A))/len(ascii_A)*100:.0f}%)")

    # Corrupt random positions and show recovery
    random.seed(42)
    successes = 0
    for trial in range(1000):
        error_bit = random.randint(1, len(encoded_A))
        corrupted = list(encoded_A)
        corrupted[error_bit - 1] ^= 1
        recovered, _ = hamming_decode(corrupted)
        if recovered == ascii_A:
            successes += 1

    print(f"    Recovery test: {successes}/1000 random single-bit errors corrected")

    print("""
    ► The syndrome is built with |= (bitwise OR) — the same bit-position
      encoding trick as De Bruijn sequences.
    ► Parity positions are powers of 2, detected with n & (n-1) == 0.
    ► Every ECC RAM module in every server uses this exact technique.
    ► QR codes, satellite links, and deep-space probes use extensions
      of this principle (Reed-Solomon, LDPC codes).
    """)


# =============================================================================
#  CHAPTER 2: GRAY CODES
#  Where only one bit changes at a time
# =============================================================================
def chapter2_gray_codes():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 2: GRAY CODES")
    print("  The encoding where adjacent values differ by exactly one bit")
    print(SEPARATOR)

    print("""
    Normal binary counting has a problem: going from 7 (0111) to
    8 (1000) flips FOUR bits simultaneously. In physical systems
    (rotary encoders, signal lines), bits don't all change at the
    exact same instant. The intermediate states cause errors.

    Gray code: only ONE bit changes between consecutive values.
    The conversion? A single XOR operation.
    """)

    def to_gray(n):
        """Convert binary to Gray code: n XOR (n >> 1)"""
        return n ^ (n >> 1)

    def from_gray(g):
        """Convert Gray code back to binary."""
        n = g
        mask = g >> 1
        while mask:
            n ^= mask
            mask >>= 1
        return n

    print("  ── Binary vs Gray Code (4-bit) ──\n")
    print(f"    {'Decimal':>8} {'Binary':>8} {'Gray':>8} {'Bits changed':>14} {'Gray bits changed':>18}")
    print(f"    {'─'*8} {'─'*8} {'─'*8} {'─'*14} {'─'*18}")

    prev_bin = 0
    prev_gray = 0
    for i in range(16):
        g = to_gray(i)
        bin_str = f"{i:04b}"
        gray_str = f"{g:04b}"

        # Count bits changed from previous
        bin_diff = bin(i ^ prev_bin).count('1') if i > 0 else 0
        gray_diff = bin(g ^ prev_gray).count('1') if i > 0 else 0

        marker = " ← multi-bit!" if bin_diff > 1 else ""
        print(f"    {i:>8} {bin_str:>8} {gray_str:>8} {bin_diff:>14} {gray_diff:>18}{marker}")

        prev_bin = i
        prev_gray = g

    # Verify round-trip
    print(f"\n  Verify: to_gray(11) = {to_gray(11)} ({to_gray(11):04b}), "
          f"from_gray({to_gray(11)}) = {from_gray(to_gray(11))}")

    # ── Application: Karnaugh Maps and Circuit Minimization ──
    print("""
    ── Applications of Gray Codes ──

    1. ROTARY ENCODERS: mechanical angle sensors on motors, volume knobs,
       and industrial equipment use Gray codes to avoid glitch states
       during rotation.

    2. GENETIC ALGORITHMS: Gray-coded chromosomes prevent the "Hamming
       cliff" problem where adjacent fitness values require many bit
       flips. This dramatically improves convergence.

    3. KARNAUGH MAPS: circuit designers arrange boolean variables in
       Gray code order so adjacent cells differ by one variable,
       making pattern recognition (and circuit minimization) visual.

    4. ANALOG-TO-DIGITAL CONVERSION: when a voltage is on the boundary
       between two digital values, Gray coding ensures the error is
       at most ±1 (not a wild jump like 0111→1000).

    5. ERROR REDUCTION IN COMMUNICATION: Gray-coded QAM constellations
       in WiFi/5G ensure that the most common errors (adjacent symbol
       confusion) cause only single-bit errors.
    """)

    # ── Demo: Genetic algorithm with Gray vs binary encoding ──
    print("  ── Demo: Genetic Algorithm — Gray vs Binary Encoding ──\n")
    print("  Problem: find x that maximizes sin(x)·x in [0, 31]\n")

    def fitness(x):
        return math.sin(x) * x if 0 <= x <= 31 else 0

    def mutate_one_bit(val, n_bits=5):
        bit = random.randint(0, n_bits - 1)
        return val ^ (1 << bit)

    def run_ga(use_gray, generations=50, pop_size=20):
        random.seed(123)
        # Initialize population
        pop = [random.randint(0, 31) for _ in range(pop_size)]
        best_fitness_history = []

        for gen in range(generations):
            # Evaluate fitness
            if use_gray:
                # Decode Gray-coded chromosome to get actual x value.
                # This is the whole point: Gray coding prevents the
                # "Hamming cliff" where adjacent values differ in many bits.
                decoded = [from_gray(ind) for ind in pop]
            else:
                decoded = list(pop)

            fits = [fitness(d) for d in decoded]
            best_idx = max(range(len(fits)), key=lambda i: fits[i])
            best_fitness_history.append(max(fits))

            # Selection: tournament
            new_pop = []
            for _ in range(pop_size):
                a, b = random.sample(range(pop_size), 2)
                winner = a if fits[a] > fits[b] else b
                child = mutate_one_bit(pop[winner])
                child &= 0x1F  # keep in 5-bit range
                new_pop.append(child)
            new_pop[0] = pop[best_idx]  # elitism
            pop = new_pop

        return best_fitness_history

    binary_history = run_ga(use_gray=False)
    gray_history = run_ga(use_gray=True)

    # Find actual optimum
    best_x = max(range(32), key=fitness)
    best_f = fitness(best_x)

    print(f"    True optimum: f({best_x}) = {best_f:.4f}")
    print(f"\n    {'Generation':>12} {'Binary GA':>12} {'Gray GA':>12}")
    print(f"    {'─'*12} {'─'*12} {'─'*12}")
    for gen in [0, 5, 10, 20, 30, 49]:
        print(f"    {gen:>12} {binary_history[gen]:>12.4f} {gray_history[gen]:>12.4f}")

    print(f"\n    Final best — Binary: {binary_history[-1]:.4f}, "
          f"Gray: {gray_history[-1]:.4f}")

    print("""
    ► The conversion n XOR (n >> 1) is TWO operations — same
      cost as Carmack's shift-and-subtract.
    ► Gray codes appear in hardware, algorithms, communication,
      and AI — all from one XOR trick.
    """)


# =============================================================================
#  CHAPTER 3: CRC — CYCLIC REDUNDANCY CHECKS
#  Polynomial arithmetic with XOR
# =============================================================================
def chapter3_crc():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 3: CRC — POLYNOMIAL ARITHMETIC WITH XOR")
    print("  How your Ethernet, USB, and ZIP files detect corruption")
    print(SEPARATOR)

    print("""
    CRC treats a message as the coefficients of a polynomial over GF(2)
    (the field with just 0 and 1, where addition = XOR).

    Example: the byte 10110011 represents x⁷ + x⁵ + x⁴ + x + 1

    To compute a CRC:
    1. Shift the message left by the CRC width (append zeros)
    2. Divide by a "generator polynomial" using XOR (no carries!)
    3. The remainder IS the CRC

    The entire operation is just XOR and shifts. No multiplication,
    no division — just the bit operations we've been studying.
    """)

    def crc_compute(data_bytes, poly, width):
        """Compute a CRC using bitwise XOR division."""
        crc = 0
        top_bit = 1 << (width - 1)

        for byte in data_bytes:
            crc ^= byte << (width - 8)
            for _ in range(8):
                if crc & top_bit:
                    crc = (crc << 1) ^ poly
                else:
                    crc = crc << 1
                crc &= (1 << width) - 1  # mask to width
        return crc

    # CRC-8 demo (used in Dallas/Maxim 1-Wire sensors, SMBus)
    CRC8_POLY = 0x07   # x⁸ + x² + x + 1
    # CRC-16 (USB)
    CRC16_POLY = 0x8005
    # CRC-32 (Ethernet, ZIP, PNG)
    CRC32_POLY = 0x04C11DB7

    print("  ── CRC in Action ──\n")

    messages = [
        b"Hello",
        b"Hello!",    # one char different
        b"Hellp",     # one bit different from "Hello"
        b"World",
        b"",
        b"\x00",
    ]

    print(f"  {'Message':>12} {'CRC-8':>10} {'CRC-16':>10} {'CRC-32':>12}")
    print(f"  {'─'*12} {'─'*10} {'─'*10} {'─'*12}")

    for msg in messages:
        c8 = crc_compute(msg, CRC8_POLY, 8)
        c16 = crc_compute(msg, CRC16_POLY, 16)
        c32 = crc_compute(msg, CRC32_POLY, 32)
        label = msg.decode('ascii', errors='replace') if msg else "(empty)"
        print(f"  {label:>12}     0x{c8:02X}     0x{c16:04X}   0x{c32:08X}")

    # Show bit-level sensitivity
    print(f"\n  ── Bit Sensitivity: 'Hello' vs 'Hellp' ──")
    b1, b2 = b"Hello", b"Hellp"
    diff = ord('o') ^ ord('p')
    print(f"    Byte difference: 'o' ({ord('o'):08b}) vs 'p' ({ord('p'):08b})")
    print(f"    XOR: {diff:08b} ({bin(diff).count('1')} bit different)")
    c1 = crc_compute(b1, CRC32_POLY, 32)
    c2 = crc_compute(b2, CRC32_POLY, 32)
    crc_diff = c1 ^ c2
    print(f"    CRC-32 diff: {crc_diff:032b} ({bin(crc_diff).count('1')} bits changed)")
    print(f"    → 1 bit input change → {bin(crc_diff).count('1')} bits CRC change (avalanche!)")

    # ── Why the polynomial matters ──
    print("""
    ── Why These Specific Polynomials? ──

    The generator polynomial determines what errors are detectable:

    CRC-32 (0x04C11DB7) guarantees detection of:
      • All single-bit errors              (always)
      • All double-bit errors              (always)
      • All odd numbers of bit errors      (always)
      • All burst errors ≤ 32 bits long    (always)
      • 99.99999995% of longer bursts      (probabilistic)

    These guarantees come from the ALGEBRAIC PROPERTIES of the
    polynomial over GF(2) — the same finite field math that
    powers Reed-Solomon codes in QR codes and Blu-ray discs.
    """)

    # Performance demonstration
    print("  ── Throughput Benchmark ──\n")
    test_data = bytes(random.randint(0, 255) for _ in range(10000))

    for name, poly, width in [("CRC-8", CRC8_POLY, 8),
                               ("CRC-16", CRC16_POLY, 16),
                               ("CRC-32", CRC32_POLY, 32)]:
        start = time.perf_counter()
        for _ in range(10):
            crc_compute(test_data, poly, width)
        elapsed = (time.perf_counter() - start) / 10
        throughput = len(test_data) / elapsed / 1024
        print(f"    {name}: {elapsed*1000:.1f}ms for 10KB ({throughput:.0f} KB/s)")

    print("""
    ► CRC is pure XOR and shifts — the simplest bit operations.
    ► In hardware (NICs, disk controllers), CRC is computed in
      a single clock cycle using shift registers — the XOR
      equivalent of Carmack's "one operation replaces many."
    ► The polynomial 0x04C11DB7 is a "magic constant" just like
      Carmack's 0x5f3759df — carefully chosen for optimal properties.
    """)


# =============================================================================
#  CHAPTER 4: INFORMATION THEORY & HUFFMAN CODING
#  Entropy: the absolute limit of compression
# =============================================================================
def chapter4_information_theory():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 4: INFORMATION THEORY & HUFFMAN CODING")
    print("  Shannon's entropy: the fundamental limit of compression")
    print(SEPARATOR)

    print("""
    In 1948, Claude Shannon proved the most profound result in
    information theory: every data source has an inherent
    "information density" called ENTROPY, measured in bits.
    You CANNOT compress below this limit. Period.

               H = -Σ p(x) · log₂(p(x))

    Low entropy  → lots of redundancy → very compressible
    High entropy → already dense      → barely compressible

    Huffman coding APPROACHES this limit by assigning shorter
    bit patterns to frequent symbols — another representation trick.
    """)

    def calculate_entropy(data):
        """Calculate Shannon entropy in bits per symbol."""
        counts = Counter(data)
        total = len(data)
        entropy = 0
        for count in counts.values():
            p = count / total
            if p > 0:
                entropy -= p * math.log2(p)
        return entropy

    # ── Entropy of different data types ──
    print("  ── Entropy of Various Data Sources ──\n")

    random.seed(42)
    sources = [
        ("All zeros", bytes(1000)),
        ("All 'A's", b"A" * 1000),
        ("English text", b"To be or not to be that is the question whether tis nobler in the mind to suffer the slings and arrows of outrageous fortune or to take arms against a sea of troubles and by opposing end them" * 5),
        ("DNA sequence", bytes(random.choice(b"ACGT") for _ in range(1000))),
        ("Random bytes", bytes(random.randint(0, 255) for _ in range(1000))),
        ("Zipf (natural)", bytes(int(random.paretovariate(1.5)) % 256 for _ in range(1000))),
    ]

    print(f"    {'Source':>18} {'Entropy':>10} {'Max (8 bits)':>13} {'Compressible':>14}")
    print(f"    {'─'*18} {'─'*10} {'─'*13} {'─'*14}")

    for name, data in sources:
        h = calculate_entropy(data)
        ratio = h / 8 * 100
        compress = f"to {ratio:.0f}%" if ratio < 90 else "barely"
        print(f"    {name:>18} {h:>9.3f} b {'8.000 b':>13} {compress:>14}")

    # ── Build a Huffman tree ──
    print(f"\n  ── Building a Huffman Code ──\n")

    class HuffmanNode:
        """Node in a Huffman tree. Leaf nodes have char set; internal nodes link left/right children."""
        def __init__(self, char=None, freq=0, left=None, right=None):
            self.char = char
            self.freq = freq
            self.left = left
            self.right = right

    def build_huffman(data):
        """Build a Huffman tree from byte data.

        Returns a dict of {byte: bit_string} codes where frequent bytes
        get shorter codes. This is a simple O(n²) implementation using
        sorted lists — production code uses a priority queue.
        """
        counts = Counter(data)
        # Create leaf nodes
        nodes = [HuffmanNode(char=ch, freq=freq) for ch, freq in counts.items()]

        # Build tree (simple O(n²) — fine for demo)
        while len(nodes) > 1:
            nodes.sort(key=lambda n: n.freq)
            left = nodes.pop(0)
            right = nodes.pop(0)
            parent = HuffmanNode(freq=left.freq + right.freq, left=left, right=right)
            nodes.append(parent)

        # Extract codes
        codes = {}
        def traverse(node, code=""):
            if node.char is not None:
                codes[node.char] = code if code else "0"
                return
            if node.left:
                traverse(node.left, code + "0")
            if node.right:
                traverse(node.right, code + "1")
        traverse(nodes[0])
        return codes

    # Demo with a small text
    text = b"abracadabra"
    counts = Counter(text)
    codes = build_huffman(text)

    print(f"    Text: \"{text.decode()}\"")
    print(f"    Character frequencies:\n")
    print(f"    {'Char':>6} {'Count':>7} {'Freq':>8} {'Fixed (3b)':>11} {'Huffman':>10} {'Savings':>9}")
    print(f"    {'─'*6} {'─'*7} {'─'*8} {'─'*11} {'─'*10} {'─'*9}")

    total_fixed = 0
    total_huffman = 0
    for ch in sorted(counts, key=lambda c: -counts[c]):
        freq = counts[ch] / len(text)
        fixed_bits = 3  # ceil(log2(5 unique chars)) = 3
        huff_bits = len(codes[ch])
        char_disp = chr(ch)
        total_fixed += fixed_bits * counts[ch]
        total_huffman += huff_bits * counts[ch]
        print(f"    '{char_disp:>3}'  {counts[ch]:>7} {freq:>8.3f}    {fixed_bits:>5} bits  {codes[ch]:>9} ({huff_bits}b)")

    h = calculate_entropy(text)
    print(f"\n    Shannon entropy: {h:.3f} bits/symbol")
    print(f"    Huffman average: {total_huffman/len(text):.3f} bits/symbol")
    print(f"    Fixed-width:     {total_fixed/len(text):.3f} bits/symbol")
    print(f"\n    Total: {total_fixed} bits (fixed) → {total_huffman} bits (Huffman)")
    print(f"    Compression: {(1-total_huffman/total_fixed)*100:.0f}% savings")

    # ── Encode and decode a full message ──
    print(f"\n  ── Full Encode/Decode Cycle ──\n")

    message = b"the quick brown fox jumps over the lazy dog"
    codes = build_huffman(message)

    # Encode
    encoded_bits = "".join(codes[ch] for ch in message)
    original_bits = len(message) * 8

    print(f"    Original: \"{message.decode()}\"")
    print(f"    Original size:  {original_bits} bits ({len(message)} bytes)")
    print(f"    Huffman size:   {len(encoded_bits)} bits ({math.ceil(len(encoded_bits)/8)} bytes)")
    print(f"    Compression:    {(1-len(encoded_bits)/original_bits)*100:.1f}%")
    print(f"    Entropy bound:  {calculate_entropy(message)*len(message):.0f} bits")
    print(f"    Efficiency:     {calculate_entropy(message)*len(message)/len(encoded_bits)*100:.1f}% of theoretical limit")

    # Decode
    reverse_codes = {code: ch for ch, code in codes.items()}
    decoded = []
    buffer = ""
    for bit in encoded_bits:
        buffer += bit
        if buffer in reverse_codes:
            decoded.append(reverse_codes[buffer])
            buffer = ""
    decoded_msg = bytes(decoded).decode()
    print(f"    Decoded:        \"{decoded_msg}\"")
    print(f"    Match:          {'✓ Perfect' if decoded_msg == message.decode() else '✗ Error!'}")

    print("""
    ► Huffman assigns shorter codes to frequent symbols — the SAME
      principle as VarInt (frequent small values get fewer bytes).
    ► Shannon's entropy is to compression what the speed of light
      is to physics: an absolute, proven, unbreakable limit.
    ► Every compression format (ZIP, gzip, Brotli, zstd) uses
      Huffman or its successor (arithmetic coding) as a final stage.
    ► The insight: REPRESENTATION COST should match INFORMATION CONTENT.
      Frequent = short. Rare = long. That's optimal.
    """)


# =============================================================================
#  CHAPTER 5: GALOIS FIELDS & REED-SOLOMON CODES
#  The math behind QR codes, CDs, RAID, and deep space
# =============================================================================
def chapter5_galois():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 5: GALOIS FIELDS (GF(2⁸))")
    print("  The finite field that protects your data")
    print(SEPARATOR)

    print("""
    Galois fields are the algebraic foundation of:
    • QR codes       • CDs/DVDs/Blu-ray   • RAID storage
    • Digital TV     • Deep-space probes   • Internet protocols

    GF(2⁸) = "the field of 256 elements" — perfect for bytes.

    In GF(2⁸):
    • Addition = XOR                    (no carrying!)
    • Multiplication = shift-and-XOR    (polynomial multiply mod a prime)

    Sound familiar? It's the SAME operations as CRC, which IS
    polynomial arithmetic over GF(2). GF(2⁸) extends this to
    enable not just error DETECTION but error CORRECTION.
    """)

    # GF(2^8) implementation using the AES irreducible polynomial
    GF_POLY = 0x11B  # x⁸ + x⁴ + x³ + x + 1 (used by AES)

    def gf_mul(a, b):
        """Multiply two elements in GF(2⁸) using shift-and-XOR.

        Works like long multiplication but over GF(2): XOR replaces addition
        (no carries). When a would overflow 8 bits, we reduce modulo the
        irreducible polynomial (only the low 8 bits, since the x⁸ term is
        implicit in the 0x11B representation).
        """
        result = 0
        for _ in range(8):
            if b & 1:
                result ^= a         # XOR (addition in GF(2))
            b >>= 1
            carry = a & 0x80        # check if a will overflow 8 bits
            a = (a << 1) & 0xFF     # shift (multiply by x)
            if carry:
                a ^= GF_POLY & 0xFF  # reduce modulo the polynomial
        return result

    def gf_pow(base, exp):
        """Exponentiation in GF(2⁸)."""
        result = 1
        for _ in range(exp):
            result = gf_mul(result, base)
        return result

    def gf_inv(a):
        """Multiplicative inverse in GF(2⁸): a^254 = a^(-1)."""
        # Fermat's little theorem: a^(2^8 - 1) = 1, so a^(-1) = a^254
        return gf_pow(a, 254)

    # ── Demo: GF(2^8) arithmetic ──
    print("  ── GF(2⁸) Arithmetic ──\n")
    print("  Addition (XOR) and multiplication (shift-and-XOR):\n")

    print(f"    {'a':>5} {'b':>5} {'a⊕b (add)':>11} {'a⊗b (mul)':>11} {'a⁻¹':>6}")
    print(f"    {'─'*5} {'─'*5} {'─'*11} {'─'*11} {'─'*6}")
    pairs = [(3, 7), (15, 4), (128, 64), (255, 1), (0x53, 0xCA)]
    for a, b in pairs:
        add = a ^ b
        mul = gf_mul(a, b)
        inv_a = gf_inv(a) if a > 0 else 0
        # Verify: a * a^(-1) should = 1
        check = gf_mul(a, inv_a) if a > 0 else 0
        print(f"    {a:>5} {b:>5}       {add:>5}       {mul:>5}  {inv_a:>5}"
              f"  (a·a⁻¹={check})")

    # ── Reed-Solomon: The Conceptual Core ──
    print(f"""
    ── Reed-Solomon Error Correction ──

    Reed-Solomon codes work by evaluating a polynomial at
    multiple points in GF(2⁸). The data bytes are coefficients;
    the parity bytes are evaluations.

    If you have n data bytes, you add 2t parity bytes.
    This allows correcting up to t byte errors — entire BYTES,
    not just bits!

    QR Code example:
    • Version 1-L: 19 data bytes + 7 parity bytes (2t=7 → corrects 3 bytes)
    • Version 1-H: 9 data bytes + 17 parity bytes (2t=17 → corrects 8 bytes)
    """)

    # Simple RS-like demonstration
    print("  ── Simplified Demo: Polynomial Evaluation in GF(2⁸) ──\n")

    # Encode "Hi" as polynomial coefficients, evaluate at generator points
    data = [ord('H'), ord('i')]  # [72, 105]
    generator_points = [1, 2, 3, 4]  # evaluate at these points

    print(f"    Data: {[chr(d) for d in data]} = {data}")
    print(f"    Polynomial: {data[0]}·x + {data[1]}  (in GF(2⁸))\n")
    print(f"    {'Point':>7} {'Evaluation':>12} {'Hex':>6}")
    print(f"    {'─'*7} {'─'*12} {'─'*6}")

    for pt in generator_points:
        # p(x) = data[0]*x + data[1]
        val = gf_mul(data[0], pt) ^ data[1]  # XOR is addition in GF
        print(f"    x = {pt:>3}   {val:>10}   0x{val:02X}")

    print("""
    If we transmit [data bytes + evaluation bytes], the receiver can:
    1. Re-evaluate the polynomial at the same points
    2. If evaluations DON'T match → errors occurred
    3. Using the Berlekamp-Massey algorithm, LOCATE and CORRECT errors

    This is how a scratched CD still plays perfectly, and how QR codes
    work even when partially covered.
    """)

    # ── Connection to AES ──
    print("""
    ── The AES Connection ──

    AES (the encryption standard protecting virtually ALL internet
    traffic) uses GF(2⁸) with polynomial 0x11B for its SubBytes step.

    The S-box computes: S(a) = affine_transform(a⁻¹ in GF(2⁸))

    That gf_inv() function we wrote above? It's the mathematical
    core of AES encryption. The same shift-and-XOR operations that
    Carmack used for fast math are what protect your bank transactions.
    """)

    # Show the AES S-box relationship
    print("    First 16 values of the GF(2⁸) inverse table:\n")
    print("    ", end="")
    for i in range(16):
        inv = gf_inv(i) if i > 0 else 0
        print(f"0x{inv:02X} ", end="")
    print()

    print("""
    ► GF(2⁸) multiplication = shift and XOR — same as CRC computation.
    ► The irreducible polynomial 0x11B is a "magic constant" chosen
      for its algebraic properties — cousin to 0x5f3759df.
    ► From QR codes to HTTPS encryption, it's all GF(2⁸) underneath:
      shift, XOR, repeat.
    """)


# =============================================================================
#  CHAPTER 6: ZOBRIST HASHING
#  XOR-based hashing for game state (chess, Go)
# =============================================================================
def chapter6_zobrist():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 6: ZOBRIST HASHING")
    print("  Hashing game states with just XOR")
    print(SEPARATOR)

    print("""
    In 1970, Albert Zobrist invented a hashing technique for
    game positions (chess, Go, checkers) that exploits the most
    beautiful property of XOR:

        a ^ b ^ b = a    (XOR is its own inverse!)

    This means you can INCREMENTALLY UPDATE a hash when a piece
    moves, instead of recomputing it from scratch:

        new_hash = old_hash ^ piece_at_old_square ^ piece_at_new_square

    One XOR per change. For chess engines evaluating millions of
    positions per second, this is the difference between winning
    and losing.
    """)

    # Build a Zobrist table for simplified chess
    random.seed(1970)  # Zobrist's publication year

    # 6 piece types × 2 colors × 64 squares = 768 random numbers
    PIECE_NAMES = ['P', 'N', 'B', 'R', 'Q', 'K']
    COLORS = ['W', 'B']

    zobrist_table = {}
    for color in COLORS:
        for piece in PIECE_NAMES:
            for square in range(64):
                zobrist_table[(color, piece, square)] = random.getrandbits(64)

    # Random value XOR'd into the hash when it's black's turn to move.
    # Distinguishes positions that are identical except for whose turn it is.
    zobrist_side = random.getrandbits(64)

    def square_name(sq):
        return chr(ord('a') + sq % 8) + str(sq // 8 + 1)

    def compute_hash(board):
        """Compute full Zobrist hash of a board position."""
        h = 0
        for (color, piece, square) in board:
            h ^= zobrist_table[(color, piece, square)]
        return h

    # ── Demo: Incremental hash updates ──
    print("  ── Demo: Chess Position Hashing ──\n")

    # Starting position for a few pieces
    board = [
        ('W', 'K', 4),   # White king on e1
        ('W', 'P', 12),  # White pawn on e2
        ('B', 'K', 60),  # Black king on e8
        ('B', 'P', 52),  # Black pawn on e7
    ]

    h = compute_hash(board)
    print(f"    Initial position:")
    for color, piece, sq in board:
        print(f"      {color}{piece} on {square_name(sq)}")
    print(f"    Hash: 0x{h:016X}\n")

    # Move: White pawn e2 → e4
    old_sq = 12  # e2
    new_sq = 28  # e4

    # Incremental update: XOR out old position, XOR in new position
    h_incremental = h ^ zobrist_table[('W', 'P', old_sq)] \
                      ^ zobrist_table[('W', 'P', new_sq)] \
                      ^ zobrist_side  # side to move changes

    # Verify by computing from scratch
    board_after = [
        ('W', 'K', 4),
        ('W', 'P', 28),  # pawn moved to e4
        ('B', 'K', 60),
        ('B', 'P', 52),
    ]
    h_full = compute_hash(board_after) ^ zobrist_side

    print(f"    After 1. e2-e4:")
    print(f"      Incremental hash: 0x{h_incremental:016X}")
    print(f"      Full recompute:   0x{h_full:016X}")
    print(f"      Match: {'✓' if h_incremental == h_full else '✗'}")

    # ── Transposition Table Demo ──
    print(f"\n  ── Transposition Table: Same Position via Different Move Orders ──\n")
    print("    In chess, the same position can arise from different move sequences.")
    print("    Zobrist hashing lets us detect this instantly.\n")

    # Position: both pawns moved two squares
    position_a = compute_hash([
        ('W', 'K', 4), ('W', 'P', 28),  # e4
        ('B', 'K', 60), ('B', 'P', 36), # e5
    ])

    # Same position, arrived differently (doesn't matter — same hash)
    position_b = compute_hash([
        ('W', 'K', 4), ('W', 'P', 28),
        ('B', 'K', 60), ('B', 'P', 36),
    ])

    print(f"    Path A (1.e4 e5):  0x{position_a:016X}")
    print(f"    Path B (same pos): 0x{position_b:016X}")
    print(f"    Same hash: {'✓' if position_a == position_b else '✗'}")

    # ── Collision probability ──
    print(f"\n  ── Collision Resistance ──\n")
    print("    With 64-bit hashes, the birthday bound gives us:")
    print(f"    Positions before 50% collision chance: ~2³² ≈ {2**32:,}")
    print(f"    A typical chess game searches ~10⁶ positions.")
    print(f"    Collision probability per game: ~{10**6 / 2**32 * 100:.6f}%")

    # ── Speed benchmark ──
    print(f"\n  ── Speed: Incremental vs Full Recompute ──\n")

    full_board = [(random.choice(COLORS), random.choice(PIECE_NAMES),
                   random.randint(0, 63)) for _ in range(16)]
    h = compute_hash(full_board)

    N = 1_000_000
    # Incremental
    start = time.perf_counter()
    for _ in range(N):
        h ^= zobrist_table[('W', 'P', 12)] ^ zobrist_table[('W', 'P', 28)]
    inc_time = time.perf_counter() - start

    # Full recompute
    start = time.perf_counter()
    for _ in range(N):
        compute_hash(full_board)
    full_time = time.perf_counter() - start

    print(f"    Incremental (2 XORs): {inc_time*1000:.0f}ms for {N:,} updates")
    print(f"    Full recompute:       {full_time*1000:.0f}ms for {N:,} computes")
    print(f"    Speedup:              {full_time/inc_time:.0f}×")

    print("""
    ► Zobrist hashing uses XOR's self-inverse property — same as
      the XOR swap trick from the bit tricks demo.
    ► Every modern chess engine (Stockfish, Leela) uses Zobrist hashing.
    ► The random table values are chosen to be statistically independent,
      making collisions astronomically unlikely — similar to how
      Carmack's constant was optimized for minimal approximation error.
    ► The same technique works for Go, Othello, puzzle solvers, and
      any system where states can be decomposed into components.
    """)


# =============================================================================
#  CHAPTER 7: CONSISTENT HASHING
#  Distributing data across servers
# =============================================================================
def chapter7_consistent_hashing():
    print(f"\n{SEPARATOR}")
    print("  CHAPTER 7: CONSISTENT HASHING")
    print("  How the internet distributes data across thousands of servers")
    print(SEPARATOR)

    print("""
    Problem: You have N servers storing cached data. When you add
    or remove a server, naive hashing (key % N) remaps ALMOST
    EVERYTHING — catastrophic for a cache.

    Consistent hashing (Karger, 1997): map both servers and keys
    onto a hash ring. Each key goes to the nearest server clockwise.

    When a server is added/removed, only ~1/N of the keys move.
    This is what powers: Amazon DynamoDB, Apache Cassandra,
    Akamai CDN, Discord, and most distributed systems.
    """)

    class ConsistentHashRing:
        """Consistent hash ring with virtual nodes."""

        def __init__(self, virtual_nodes=150):
            self.virtual_nodes = virtual_nodes
            self.ring = {}  # hash → server name
            self.sorted_hashes = []
            self.servers = set()

        def _hash(self, key):
            """Hash a string to a point on the ring [0, 2^32)."""
            h = hashlib.md5(key.encode()).digest()
            return int.from_bytes(h[:4], 'big')

        def add_server(self, server):
            self.servers.add(server)
            for i in range(self.virtual_nodes):
                h = self._hash(f"{server}:vn{i}")
                self.ring[h] = server
            self.sorted_hashes = sorted(self.ring.keys())

        def remove_server(self, server):
            self.servers.discard(server)
            self.ring = {h: s for h, s in self.ring.items() if s != server}
            self.sorted_hashes = sorted(self.ring.keys())

        def get_server(self, key):
            """Find which server a key maps to."""
            if not self.ring:
                return None
            h = self._hash(key)
            # Binary search for the first server hash >= key hash
            idx = bisect.bisect_left(self.sorted_hashes, h)
            if idx >= len(self.sorted_hashes):
                idx = 0  # wrap around the ring (ring topology: last → first)
            return self.ring[self.sorted_hashes[idx]]

    # ── Demo: Build a cluster ──
    ring = ConsistentHashRing(virtual_nodes=150)
    servers = ["server-A", "server-B", "server-C", "server-D", "server-E"]

    for s in servers:
        ring.add_server(s)

    # Assign keys
    keys = [f"user:{i}" for i in range(10000)]
    assignments = {k: ring.get_server(k) for k in keys}

    # Distribution
    dist = Counter(assignments.values())
    print(f"\n  ── Initial Cluster: {len(servers)} servers, {len(keys):,} keys ──\n")
    print(f"    {'Server':>12} {'Keys':>8} {'Share':>8} {'Bar':>25}")
    print(f"    {'─'*12} {'─'*8} {'─'*8} {'─'*25}")
    for server in sorted(servers):
        count = dist[server]
        share = count / len(keys) * 100
        bar = "█" * int(share / 2)
        print(f"    {server:>12} {count:>8} {share:>7.1f}% {bar}")

    ideal = len(keys) / len(servers)
    max_dev = max(abs(dist[s] - ideal) / ideal * 100 for s in servers)
    print(f"\n    Ideal: {ideal:.0f} keys each. Max deviation: {max_dev:.1f}%")

    # ── What happens when a server is added? ──
    print(f"\n  ── Adding 'server-F' to the cluster ──\n")
    ring.add_server("server-F")

    new_assignments = {k: ring.get_server(k) for k in keys}
    moved = sum(1 for k in keys if assignments[k] != new_assignments[k])

    new_dist = Counter(new_assignments.values())
    print(f"    {'Server':>12} {'Before':>8} {'After':>8} {'Change':>8}")
    print(f"    {'─'*12} {'─'*8} {'─'*8} {'─'*8}")
    for server in sorted(set(servers + ["server-F"])):
        before = dist.get(server, 0)
        after = new_dist.get(server, 0)
        change = after - before
        sign = "+" if change > 0 else ""
        print(f"    {server:>12} {before:>8} {after:>8} {sign+str(change):>8}")

    print(f"\n    Keys remapped: {moved:,} / {len(keys):,} ({moved/len(keys)*100:.1f}%)")
    print(f"    Ideal remap:   ~{len(keys)//6:,} (~{100/6:.1f}%)")

    # ── What happens when a server dies? ──
    print(f"\n  ── Removing 'server-C' (simulating failure) ──\n")
    ring.remove_server("server-C")

    fail_assignments = {k: ring.get_server(k) for k in keys}
    moved_fail = sum(1 for k in keys if new_assignments[k] != fail_assignments[k])

    fail_dist = Counter(fail_assignments.values())
    print(f"    {'Server':>12} {'Before':>8} {'After':>8}")
    print(f"    {'─'*12} {'─'*8} {'─'*8}")
    for server in sorted(set(servers + ["server-F"])):
        before = new_dist.get(server, 0)
        after = fail_dist.get(server, 0)
        print(f"    {server:>12} {before:>8} {after:>8}")

    print(f"\n    Keys remapped: {moved_fail:,} / {len(keys):,} ({moved_fail/len(keys)*100:.1f}%)")
    print(f"    Only server-C's keys moved — everyone else kept theirs!")

    # ── Comparison with naive hashing ──
    print(f"\n  ── Consistent vs Naive Hashing: Key Stability ──\n")

    def naive_hash(key):
        """Deterministic hash for reproducible output."""
        return int(hashlib.md5(key.encode()).hexdigest(), 16)

    def naive_assign(keys, n_servers):
        return {k: naive_hash(k) % n_servers for k in keys}

    naive_5 = naive_assign(keys, 5)
    naive_6 = naive_assign(keys, 6)
    naive_moved = sum(1 for k in keys if naive_5[k] != naive_6[k])

    print(f"    Adding 1 server to 5-server cluster (10,000 keys):")
    print(f"      Naive (key % N):    {naive_moved:,} keys remapped ({naive_moved/len(keys)*100:.0f}%)")
    print(f"      Consistent hashing: {moved:,} keys remapped ({moved/len(keys)*100:.1f}%)")
    print(f"      Improvement:        {naive_moved/max(moved,1):.0f}× fewer remaps")

    print("""
    ► Consistent hashing maps both keys AND servers through the
      same hash function onto a ring — same dual-interpretation
      principle: a hash value is simultaneously a "key address"
      and a "server address."
    ► Virtual nodes (150 per server) ensure uniform distribution —
      the same problem Fibonacci hashing solves for hash tables.
    ► This powers the backbone of cloud computing. Every time you
      load a webpage, consistent hashing decides which server
      handles your request.
    """)


# =============================================================================
#  EPILOGUE: THE MAP OF CONNECTIONS
# =============================================================================
def epilogue():
    print(f"\n{SEPARATOR}")
    print("  EPILOGUE: THE MAP OF CONNECTIONS")
    print(SEPARATOR)
    print("""
    We started with 16 lines of C code from a 1999 game engine.
    Here's where the journey took us:

    ┌─────────────────────────────────────────────────────────────┐
    │                                                             │
    │   Carmack's 0x5f3759df                                      │
    │        │                                                    │
    │        ├── IEEE 754 bit reinterpretation                    │
    │        │     ├── Fast math library (√x, log, pow, sigmoid)  │
    │        │     ├── LSB steganography                          │
    │        │     └── SWAR pixel blending                        │
    │        │                                                    │
    │        ├── Magic constants from number theory                │
    │        │     ├── 0x9E3779B9 (golden ratio → Fibonacci hash) │
    │        │     ├── 0x077CB531 (De Bruijn → bit position)      │
    │        │     ├── 0x04C11DB7 (CRC-32 polynomial)             │
    │        │     └── 0x11B (GF(2⁸) → AES, Reed-Solomon)        │
    │        │                                                    │
    │        ├── XOR / shift / mask operations                    │
    │        │     ├── Gray codes (1-bit transitions)             │
    │        │     ├── Zobrist hashing (game state)               │
    │        │     ├── XorShift PRNG (random numbers)             │
    │        │     ├── Hamming codes (error correction)           │
    │        │     └── CRC (error detection)                      │
    │        │                                                    │
    │        ├── Representation as hidden channel (Conway)         │
    │        │     ├── Huffman coding (frequency → code length)   │
    │        │     ├── VarInt (continuation bits)                 │
    │        │     ├── File format magic bytes                    │
    │        │     └── Mixed-radix steganography                  │
    │        │                                                    │
    │        └── Hash-based data structures                       │
    │              ├── Bloom filters (membership testing)          │
    │              ├── Morton codes (spatial indexing)             │
    │              └── Consistent hashing (distributed systems)   │
    │                                                             │
    └─────────────────────────────────────────────────────────────┘

    Every branch traces back to one realization:

       "The representation of data has structure.
        That structure is a tool."

    Carmack used it to make a game run fast.
    Hamming used it to make data survive errors.
    Shannon used it to define the limits of communication.
    Conway used it to break a theorem in analysis.

    They all looked at the same ones and zeros — and saw more
    than anyone else.

    ────────────────────────────────────────────────────────────

    "In the beginner's mind there are many possibilities,
     in the expert's mind there are few."
                                          — Shunryu Suzuki

    The trick is to keep seeing possibilities.

    ────────────────────────────────────────────────────────────
    """)


# =============================================================================
# RUN
# =============================================================================
if __name__ == "__main__":
    print("\n" + "█" * 72)
    print("█  THE DEEPER FOUNDATIONS                                            █")
    print("█  Error correction, information theory, cryptography & distribution █")
    print("█" * 72)

    chapter1_hamming()
    chapter2_gray_codes()
    chapter3_crc()
    chapter4_information_theory()
    chapter5_galois()
    chapter6_zobrist()
    chapter7_consistent_hashing()
    epilogue()
