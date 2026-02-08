"""
=============================================================================
  PRACTICAL APPLICATIONS TOOLKIT
  Real, working tools built from Carmack/Conway/bit-trick principles
=============================================================================

  Everything here WORKS. These aren't toy demos — they're stripped-down
  versions of techniques used in production systems. Each one traces
  directly back to the core insight: exploit the structure of
  how data is represented.
"""

import bisect
import struct
import math
import time
import random
import hashlib

SEPARATOR = "=" * 72

# ─── Utility: Carmack-style bit reinterpretation ─────────────────────────────
def float_to_int(f):
    """Reinterpret a float's raw bits as a 32-bit signed integer.

    This is the Python equivalent of Carmack's *(long *)&y — the same
    memory, read as a different type. Uses struct.pack/unpack because
    Python doesn't allow raw pointer casts.
    """
    return struct.unpack('>i', struct.pack('>f', f))[0]

def int_to_float(i):
    """Reinterpret a 32-bit signed integer's raw bits as a float."""
    return struct.unpack('>f', struct.pack('>i', i))[0]


# =============================================================================
#  APPLICATION 1: FAST MATH LIBRARY
#  Carmack-family tricks, production-ready, with benchmarks
# =============================================================================
def app1_fast_math():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 1: FAST MATH LIBRARY")
    print("  Drop-in replacements for expensive math operations")
    print(SEPARATOR)

    # ── Fast inverse square root (the original) ──
    def fast_rsqrt(x):
        """Fast inverse square root — the original Carmack/Quake III trick.

        0x5f3759df encodes a clever initial guess using the IEEE 754 exponent.
        The Newton step refines it to ~0.17% accuracy.
        See bit_tricks_demo.py for the full derivation.
        """
        i = float_to_int(x)
        i = 0x5f3759df - (i >> 1)   # initial guess via bit hack
        y = int_to_float(i)
        y = y * (1.5 - 0.5 * x * y * y)  # one Newton-Raphson refinement
        return y

    # ── Fast square root ──
    def fast_sqrt(x):
        """Fast square root using a sqrt-specific magic constant.

        0x1FBD1DF5 is the sqrt analogue of Carmack's 0x5f3759df — derived
        the same way (halving the exponent bias, but for x^0.5 instead of
        x^-0.5). The Newton step uses the Babylonian method: y = (y + x/y)/2.
        """
        if x <= 0:
            return 0.0
        i = float_to_int(x)
        i = (i >> 1) + 0x1FBD1DF5    # initial guess via exponent manipulation
        y = int_to_float(i)
        y = 0.5 * (y + x / y)        # one Babylonian/Newton refinement
        return y

    # ── Fast log2 ──
    def fast_log2(x):
        """Fast log₂(x) by reading the IEEE 754 exponent directly.

        0x3F800000 = float(1.0) as integer (exponent bias point).
        0x00800000 = 2²³ (number of mantissa bits). Dividing by it
        converts the integer exponent field into the actual log value.
        """
        i = float_to_int(x)
        return (i - 0x3F800000) / 0x00800000

    # ── Fast 2^x ──
    def fast_pow2(x):
        """Fast 2^x — the inverse of fast_log2."""
        i = int(x * 0x00800000) + 0x3F800000
        i = max(0x00800001, min(0x7EFFFFFF, i))  # clamp to valid float range
        return int_to_float(i)

    # ── Fast ln(x) ──
    def fast_ln(x):
        return fast_log2(x) * 0.6931471805599453  # ln(2)

    # ── Fast x^p (arbitrary power) ──
    def fast_pow(base, exp):
        """Fast base^exp for arbitrary power — generalized Carmack trick."""
        i = float_to_int(base)
        i = int(exp * (i - 0x3F800000)) + 0x3F800000
        i = max(0x00800001, min(0x7EFFFFFF, i))  # clamp to valid float range
        return int_to_float(i)

    # ── Fast reciprocal ──
    def fast_recip(x):
        """Fast reciprocal (1/x) using a magic constant from the same family.

        0x7EF311C3 is the reciprocal analogue of 0x5f3759df. Found by
        the same algebraic analysis of the IEEE 754 exponent bias.
        """
        i = float_to_int(x)
        i = 0x7EF311C3 - i             # magic constant for 1/x
        y = int_to_float(i)
        y = y * (2.0 - x * y)          # one Newton-Raphson refinement
        return y

    # ── Fast sigmoid (used in neural networks) ──
    def fast_sigmoid(x):
        # sigmoid(x) = 1 / (1 + e^(-x))
        # Use fast_pow2 + fast_recip for a branchless approximation
        return 1.0 / (1.0 + fast_pow2(-x * 1.4426950408889634))  # 1/ln(2)

    # ── Benchmark everything ──
    print("""
    These functions replace expensive math.* calls with a few
    integer operations + one Newton step. Let's benchmark them.
    """)

    test_values = [0.01, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 100.0, 10000.0]

    functions = [
        ("1/√x",     fast_rsqrt, lambda x: 1.0/math.sqrt(x), test_values),
        ("√x",       fast_sqrt,  math.sqrt,                   test_values),
        ("log₂(x)",  fast_log2,  math.log2,                   test_values),
        ("2^x",      fast_pow2,  lambda x: 2**x,              [0.5, 1, 2, 3, 5, 8, 10, 15, 20]),
        ("ln(x)",    fast_ln,    math.log,                     test_values),
        ("x^2.5",    lambda x: fast_pow(x, 2.5), lambda x: x**2.5, [1.0, 2.0, 3.0, 5.0, 10.0]),
        ("1/x",      fast_recip, lambda x: 1.0/x,             test_values),
        ("sigmoid",  fast_sigmoid, lambda x: 1/(1+math.exp(-x)), [-5, -2, -1, 0, 1, 2, 5]),
    ]

    for name, fast_fn, exact_fn, vals in functions:
        print(f"\n  ── {name} ──")
        print(f"  {'x':>10} {'Fast':>14} {'Exact':>14} {'Error':>10}")
        print(f"  {'─'*10} {'─'*14} {'─'*14} {'─'*10}")

        max_err = 0
        for x in vals:
            try:
                fast = fast_fn(x)
                exact = exact_fn(x)
                if exact != 0:
                    err = abs(fast - exact) / abs(exact) * 100
                else:
                    err = abs(fast - exact) * 100
                max_err = max(max_err, err)
                print(f"  {x:>10.3f} {fast:>14.6f} {exact:>14.6f} {err:>9.4f}%")
            except (ValueError, OverflowError, ZeroDivisionError):
                print(f"  {x:>10.3f} {'(overflow)':>14} {'—':>14}")
        print(f"  Max error: {max_err:.4f}%")

    # Speed benchmark
    print(f"\n  ── Speed Comparison (1,000,000 calls) ──\n")
    N = 1_000_000
    test_x = [random.uniform(0.1, 100.0) for _ in range(N)]

    benchmarks = [
        ("math.sqrt",      lambda: [math.sqrt(x) for x in test_x]),
        ("fast_sqrt",      lambda: [fast_sqrt(x) for x in test_x]),
        ("1/math.sqrt",    lambda: [1.0/math.sqrt(x) for x in test_x]),
        ("fast_rsqrt",     lambda: [fast_rsqrt(x) for x in test_x]),
        ("math.log2",      lambda: [math.log2(x) for x in test_x]),
        ("fast_log2",      lambda: [fast_log2(x) for x in test_x]),
    ]

    results = []
    for label, fn in benchmarks:
        start = time.perf_counter()
        fn()
        elapsed = time.perf_counter() - start
        results.append((label, elapsed))

    print(f"  {'Function':>16} {'Time (ms)':>12} {'Relative':>10}")
    print(f"  {'─'*16} {'─'*12} {'─'*10}")
    # Group in pairs
    for i in range(0, len(results), 2):
        std_label, std_time = results[i]
        fast_label, fast_time = results[i+1]
        print(f"  {std_label:>16} {std_time*1000:>11.1f}ms {'(baseline)':>10}")
        speedup = std_time / fast_time if fast_time > 0 else float('inf')
        print(f"  {fast_label:>16} {fast_time*1000:>11.1f}ms {speedup:>9.2f}×")
        print()

    print("""
    ► NOTE: In Python, struct.pack overhead dominates. In C/C++,
      these tricks are direct memory reads — 5-10× faster than
      standard library calls on systems without hardware support.
    ► The sigmoid approximation is used in real ML inference engines
      on embedded devices (TinyML, edge computing).
    ► These are the SAME tricks, just packaged for practical use.
    """)


# =============================================================================
#  APPLICATION 2: SPATIAL INDEX (Morton Code / Z-Order)
#  Fast nearest-neighbor search for 2D points
# =============================================================================
def app2_spatial_index():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 2: SPATIAL INDEX")
    print("  Fast search across 2D points using Morton codes")
    print(SEPARATOR)

    print("""
    Problem: You have 100,000 restaurants on a map. A user wants to
    find all restaurants within 500m of their location.

    Naive approach: check distance to all 100,000 → O(n)
    Morton code approach: encode coordinates into Z-order,
    sort once, then use range queries → O(log n)

    This is how real spatial databases work (PostGIS, S2 geometry).
    """)

    # ── Morton encoding for 2D coordinates ──
    def spread_bits(x):
        """Interleave zero bits between each bit of x for Morton encoding.

        Each mask isolates alternating groups and shifts them apart
        progressively. Result: bits of x occupy even positions, leaving
        odd positions free for the y coordinate's bits.
        """
        x &= 0x0000FFFF
        x = (x | (x << 8)) & 0x00FF00FF   # spread by 8
        x = (x | (x << 4)) & 0x0F0F0F0F   # spread by 4
        x = (x | (x << 2)) & 0x33333333   # spread by 2
        x = (x | (x << 1)) & 0x55555555   # spread by 1
        return x

    def morton_encode(x, y):
        return spread_bits(x) | (spread_bits(y) << 1)

    def morton_decode(z):
        def compact_bits(x):
            """Reverse of spread_bits: extract every other bit into a dense value."""
            x &= 0x55555555
            x = (x | (x >> 1)) & 0x33333333
            x = (x | (x >> 2)) & 0x0F0F0F0F
            x = (x | (x >> 4)) & 0x00FF00FF
            x = (x | (x >> 8)) & 0x0000FFFF
            return x
        return compact_bits(z), compact_bits(z >> 1)

    # ── Generate a city with restaurants ──
    random.seed(42)
    NUM_POINTS = 100_000
    GRID_SIZE = 10000  # 10km × 10km grid in meters

    print(f"\n  Generating {NUM_POINTS:,} random restaurant locations...")

    # Cluster restaurants around a few "neighborhoods"
    neighborhoods = [(2000, 3000), (5000, 5000), (7000, 2000),
                     (3000, 8000), (8000, 7000), (5000, 1000)]
    points = []
    for i in range(NUM_POINTS):
        cx, cy = random.choice(neighborhoods)
        x = int(max(0, min(GRID_SIZE-1, random.gauss(cx, 800))))
        y = int(max(0, min(GRID_SIZE-1, random.gauss(cy, 800))))
        points.append((x, y, f"Restaurant_{i}"))

    # Build Morton-coded index
    print("  Building Morton-coded spatial index...")
    start = time.perf_counter()
    morton_index = []
    for x, y, name in points:
        code = morton_encode(x, y)
        morton_index.append((code, x, y, name))
    morton_index.sort()  # Sort by Morton code = sort spatially!
    build_time = time.perf_counter() - start
    print(f"  Index built in {build_time*1000:.1f}ms")

    # ── Query: find points near a location ──
    def query_naive(points, qx, qy, radius):
        """Brute force: check every point."""
        results = []
        r2 = radius * radius
        for x, y, name in points:
            dx, dy = x - qx, y - qy
            if dx*dx + dy*dy <= r2:
                results.append((x, y, name))
        return results

    def query_morton(morton_index, qx, qy, radius):
        """Morton code range query with distance filter."""
        # Find the bounding box in Morton space
        min_x = max(0, qx - radius)
        min_y = max(0, qy - radius)
        max_x = min(GRID_SIZE-1, qx + radius)
        max_y = min(GRID_SIZE-1, qy + radius)

        # Get Morton code bounds (conservative — may include extra cells)
        lo = morton_encode(min_x, min_y)
        hi = morton_encode(max_x, max_y)

        # Binary search to find range start
        start_idx = bisect.bisect_left(morton_index, (lo,))
        end_idx = bisect.bisect_right(morton_index, (hi, float('inf'), float('inf'), ''))

        # Filter candidates by actual distance
        results = []
        r2 = radius * radius
        for i in range(max(0, start_idx), min(len(morton_index), end_idx)):
            _, x, y, name = morton_index[i]
            dx, dy = x - qx, y - qy
            if dx*dx + dy*dy <= r2:
                results.append((x, y, name))
        return results

    # Run queries
    queries = [
        (5000, 5000, 500, "City center, 500m radius"),
        (2000, 3000, 300, "Neighborhood A, 300m radius"),
        (5000, 5000, 100, "Precise search, 100m radius"),
        (5000, 5000, 2000, "Wide search, 2km radius"),
    ]

    print(f"\n  ── Search Benchmarks: {NUM_POINTS:,} restaurants ──\n")
    print(f"  {'Query':>35} {'Naive':>10} {'Morton':>10} {'Speedup':>9} {'Found':>7}")
    print(f"  {'─'*35} {'─'*10} {'─'*10} {'─'*9} {'─'*7}")

    for qx, qy, radius, label in queries:
        # Naive timing
        start = time.perf_counter()
        for _ in range(10):
            naive_results = query_naive(points, qx, qy, radius)
        naive_time = (time.perf_counter() - start) / 10

        # Morton timing
        start = time.perf_counter()
        for _ in range(10):
            morton_results = query_morton(morton_index, qx, qy, radius)
        morton_time = (time.perf_counter() - start) / 10

        speedup = naive_time / morton_time if morton_time > 0 else float('inf')
        print(f"  {label:>35} {naive_time*1000:>9.2f}ms {morton_time*1000:>9.2f}ms {speedup:>8.1f}× {len(naive_results):>7}")

    print("""
    ► Morton coding turns a 2D search into a 1D range query.
    ► Small radius queries benefit most — they examine very few candidates.
    ► This is the foundation of spatial databases, game collision
      detection, and GIS systems. All from bit interleaving!
    ► The same trick extends to 3D (interleave 3 coordinates) for
      octrees in game engines and scientific simulations.
    """)


# =============================================================================
#  APPLICATION 3: DATA STEGANOGRAPHY
#  Hide messages in ordinary-looking data
# =============================================================================
def app3_steganography():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 3: DATA STEGANOGRAPHY")
    print("  Hiding messages in plain sight using representation tricks")
    print(SEPARATOR)

    print("""
    Conway's insight: a number can secretly encode another number
    in its digit representation. Let's apply this practically:

    Hide a text message inside a list of "ordinary-looking" sensor
    readings. An observer sees normal temperature data; the
    recipient applies the decoding rule and extracts the message.
    """)

    # ── Method 1: LSB Steganography (Bit-level, Carmack style) ──
    print("  ── Method 1: Least-Significant-Bit Embedding ──\n")

    def encode_lsb(cover_values, message):
        """Hide message bits in the LSBs of float values."""
        # Convert message to bits
        msg_bits = []
        for ch in message:
            for bit in range(7, -1, -1):
                msg_bits.append((ord(ch) >> bit) & 1)

        # Add length header (16 bits)
        length = len(message)
        header = []
        for bit in range(15, -1, -1):
            header.append((length >> bit) & 1)
        all_bits = header + msg_bits

        # Embed each bit into the LSB of a float's integer representation
        stego_values = list(cover_values)
        for i, bit in enumerate(all_bits):
            if i >= len(stego_values):
                break
            int_rep = float_to_int(stego_values[i])
            int_rep = (int_rep & ~1) | bit  # Clear LSB, set to message bit
            stego_values[i] = int_to_float(int_rep)
        return stego_values

    def decode_lsb(stego_values):
        """Extract hidden message from LSBs of float values."""
        # Read length header (16 bits)
        length = 0
        for i in range(16):
            int_rep = float_to_int(stego_values[i])
            length = (length << 1) | (int_rep & 1)

        # Read message bits
        message = ""
        for ch_idx in range(length):
            char_val = 0
            for bit in range(8):
                i = 16 + ch_idx * 8 + bit
                if i >= len(stego_values):
                    break
                int_rep = float_to_int(stego_values[i])
                char_val = (char_val << 1) | (int_rep & 1)
            message += chr(char_val)
        return message

    # Generate "sensor data" (cover values)
    random.seed(42)
    sensor_readings = [random.uniform(20.0, 25.0) for _ in range(200)]
    secret_message = "Meet at dawn"

    stego_data = encode_lsb(sensor_readings, secret_message)

    print(f"    Secret message: \"{secret_message}\"")
    print(f"    Cover data: {len(sensor_readings)} temperature readings")
    print(f"\n    Sample comparison (original vs. modified):\n")
    print(f"    {'#':>4} {'Original':>18} {'With Message':>18} {'Difference':>14}")
    print(f"    {'─'*4} {'─'*18} {'─'*18} {'─'*14}")
    for i in range(12):
        diff = abs(stego_data[i] - sensor_readings[i])
        print(f"    {i:>4} {sensor_readings[i]:>18.10f} {stego_data[i]:>18.10f} {diff:>14.2e}")

    recovered = decode_lsb(stego_data)
    print(f"\n    Decoded message: \"{recovered}\"")

    # Measure distortion
    max_diff = max(abs(a-b) for a, b in zip(sensor_readings, stego_data))
    avg_diff = sum(abs(a-b) for a, b in zip(sensor_readings, stego_data)) / len(sensor_readings)
    print(f"\n    Max distortion:     {max_diff:.2e}")
    print(f"    Average distortion: {avg_diff:.2e}")
    print(f"    Bits used: {(16 + len(secret_message)*8)} of {len(sensor_readings)*32} ({(16+len(secret_message)*8)/(len(sensor_readings)*32)*100:.3f}%)")

    # ── Method 2: Mixed-Radix (Conway style) ──
    print("\n  ── Method 2: Mixed-Radix Encoding (Conway-inspired) ──\n")

    def encode_mixed_radix(message, base=256, cover_range=(1000, 9999)):
        """
        Encode a message by constructing integers whose representation
        in a chosen base has a specific tail pattern — Conway's method.
        """
        encoded = []
        for ch in message:
            byte_val = ord(ch)
            # Pick a random "prefix" in the cover range
            prefix = random.randint(cover_range[0], cover_range[1])
            # Embed the byte as: prefix * 256 + byte_val
            # The number looks ordinary, but modular extraction reveals the message
            combined = prefix * base + byte_val
            encoded.append(combined)
        return encoded

    def decode_mixed_radix(encoded, base=256):
        """Extract hidden message from mixed-radix encoded integers."""
        message = ""
        for val in encoded:
            byte_val = val % base   # Extract the hidden channel
            message += chr(byte_val)
        return message

    random.seed(2026)
    secret = "Attack at dawn!"
    encoded_ints = encode_mixed_radix(secret)
    decoded_msg = decode_mixed_radix(encoded_ints)

    print(f"    Message: \"{secret}\"")
    print(f"    Encoded as 'ordinary' integers:\n")
    print(f"    {'Char':>6} {'Integer':>10} {'Looks like':>12} {'mod 256':>9} {'→ Char':>8}")
    print(f"    {'─'*6} {'─'*10} {'─'*12} {'─'*9} {'─'*8}")
    for ch, val in zip(secret, encoded_ints):
        decoded = val % 256
        print(f"    '{ch:>3}'  {val:>10} {'order #' + str(val):>12} {decoded:>9}       {chr(decoded)}")

    print(f"\n    Decoded: \"{decoded_msg}\"")

    print("""
    ► Method 1 (LSB): Exploits Carmack's insight — a float's least
      significant bit is invisible to normal observation but can
      carry a hidden message. Distortion is ~10⁻⁷ per value.

    ► Method 2 (Mixed-Radix): Conway's principle — the smaller base
      (message data) hides inside the larger number representation.
      Each integer looks like an ordinary order number or ID.

    ► Real-world uses: digital watermarking, covert channels,
      tamper detection in financial data, provenance tracking.
    """)


# =============================================================================
#  APPLICATION 4: FAST HASH TABLE
#  Fibonacci hashing for perfect distribution
# =============================================================================
def app4_hash_table():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 4: HASH TABLE WITH FIBONACCI HASHING")
    print("  Building a fast, well-distributed hash map from scratch")
    print(SEPARATOR)

    print("""
    Hash tables are the most-used data structure in computing.
    The quality of the hash function determines EVERYTHING about
    performance. Bad hash → clustering → slow lookups.

    We'll build one using the golden ratio constant (0x9E3779B9)
    and compare it against naive modular hashing.
    """)

    class FibonacciHashMap:
        """A hash map using Fibonacci hashing for near-perfect distribution."""

        GOLDEN = 0x9E3779B9  # 2^32 / φ

        def __init__(self, capacity_bits=10):
            self.bits = capacity_bits
            self.capacity = 1 << capacity_bits
            self.mask = self.capacity - 1
            self.shift = 32 - capacity_bits
            self.buckets = [[] for _ in range(self.capacity)]
            self.size = 0

        def _hash(self, key):
            """Fibonacci hash: multiply by golden ratio, take top bits."""
            if isinstance(key, str):
                h = 0
                for ch in key:
                    h = ((h * 31) + ord(ch)) & 0xFFFFFFFF
            else:
                h = key & 0xFFFFFFFF
            return ((h * self.GOLDEN) & 0xFFFFFFFF) >> self.shift

        def put(self, key, value):
            idx = self._hash(key)
            bucket = self.buckets[idx]
            for i, (k, v) in enumerate(bucket):
                if k == key:
                    bucket[i] = (key, value)
                    return
            bucket.append((key, value))
            self.size += 1

        def get(self, key, default=None):
            idx = self._hash(key)
            for k, v in self.buckets[idx]:
                if k == key:
                    return v
            return default

        def distribution_stats(self):
            lengths = [len(b) for b in self.buckets]
            non_empty = sum(1 for l in lengths if l > 0)
            max_len = max(lengths)
            avg_len = sum(lengths) / non_empty if non_empty > 0 else 0
            variance = sum((l - avg_len)**2 for l in lengths if l > 0) / max(non_empty, 1)
            return non_empty, max_len, avg_len, variance

    class NaiveHashMap:
        """A hash map using simple modular hashing (typically bad)."""

        def __init__(self, capacity_bits=10):
            self.capacity = 1 << capacity_bits
            self.buckets = [[] for _ in range(self.capacity)]
            self.size = 0

        def _hash(self, key):
            if isinstance(key, str):
                h = 0
                for ch in key:
                    h = h * 31 + ord(ch)
            else:
                h = key
            return h % self.capacity

        def put(self, key, value):
            idx = self._hash(key)
            bucket = self.buckets[idx]
            for i, (k, v) in enumerate(bucket):
                if k == key:
                    bucket[i] = (key, value)
                    return
            bucket.append((key, value))
            self.size += 1

        def get(self, key, default=None):
            idx = self._hash(key)
            for k, v in self.buckets[idx]:
                if k == key:
                    return v
            return default

        def distribution_stats(self):
            lengths = [len(b) for b in self.buckets]
            non_empty = sum(1 for l in lengths if l > 0)
            max_len = max(lengths)
            avg_len = sum(lengths) / non_empty if non_empty else 0
            variance = sum((l - avg_len)**2 for l in lengths if l > 0) / max(non_empty, 1)
            return non_empty, max_len, avg_len, variance

    # ── Test 1: Sequential integer keys (worst case for naive) ──
    print("\n  ── Test 1: Sequential integers (pathological for naive hashing) ──\n")

    for bits in [10]:
        fib_map = FibonacciHashMap(bits)
        naive_map = NaiveHashMap(bits)

        N = 5000
        for i in range(N):
            fib_map.put(i, f"value_{i}")
            naive_map.put(i, f"value_{i}")

        print(f"    {N:,} sequential keys in {1<<bits} buckets:\n")
        for label, hm in [("Fibonacci", fib_map), ("Naive mod", naive_map)]:
            non_empty, max_chain, avg_chain, variance = hm.distribution_stats()
            print(f"    {label:>12}: buckets used={non_empty:>5}/{1<<bits}  "
                  f"max chain={max_chain:>3}  avg={avg_chain:.1f}  variance={variance:.2f}")

    # ── Test 2: Realistic string keys ──
    print("\n  ── Test 2: Realistic string keys ──\n")

    words = [f"user_{i}@email.com" for i in range(3000)] + \
            [f"item_{i}" for i in range(2000)]

    fib_map = FibonacciHashMap(10)
    naive_map = NaiveHashMap(10)
    for w in words:
        fib_map.put(w, True)
        naive_map.put(w, True)

    print(f"    {len(words):,} email/item strings in {1<<10} buckets:\n")
    for label, hm in [("Fibonacci", fib_map), ("Naive mod", naive_map)]:
        non_empty, max_chain, avg_chain, variance = hm.distribution_stats()
        print(f"    {label:>12}: buckets used={non_empty:>5}/{1<<10}  "
              f"max chain={max_chain:>3}  avg={avg_chain:.1f}  variance={variance:.2f}")

    # ── Test 3: Lookup speed ──
    print("\n  ── Test 3: Lookup Speed Benchmark ──\n")

    # Build both maps with same data
    fib_map = FibonacciHashMap(12)
    naive_map = NaiveHashMap(12)
    random.seed(42)
    keys = [f"key_{random.randint(0, 100000)}" for _ in range(10000)]
    for k in keys:
        fib_map.put(k, True)
        naive_map.put(k, True)

    lookup_keys = random.choices(keys, k=100000)

    for label, hm in [("Fibonacci", fib_map), ("Naive", naive_map)]:
        start = time.perf_counter()
        for k in lookup_keys:
            hm.get(k)
        elapsed = time.perf_counter() - start
        print(f"    {label:>12}: {len(lookup_keys):,} lookups in {elapsed*1000:.1f}ms "
              f"({elapsed/len(lookup_keys)*1e6:.2f}μs/lookup)")

    print("""
    ► Fibonacci hashing uses the golden ratio constant 0x9E3779B9 —
      the same class of "magic constant" as Carmack's 0x5f3759df.
    ► Lower variance = more uniform distribution = shorter chains.
    ► The golden ratio produces MAXIMALLY uniform scatter, a property
      proven by the three-distance theorem in number theory.
    ► Python's dict, Rust's HashMap, and Java's ConcurrentHashMap
      all use variants of this technique.
    """)


# =============================================================================
#  APPLICATION 5: PSEUDO-RANDOM NUMBER GENERATOR
#  Building a PRNG from bit-mixing principles
# =============================================================================
def app5_prng():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 5: BUILDING A PRNG FROM SCRATCH")
    print("  Pseudo-random number generation via bit mixing")
    print(SEPARATOR)

    print("""
    Random number generators are built from the SAME bit-mixing
    operations we've been studying: XOR, shifts, and magic multipliers.

    Let's build three PRNGs and test their quality:
    """)

    # ── PRNG 1: XorShift (George Marsaglia, 2003) ──
    class XorShift32:
        """XorShift: random numbers from ONLY shift and XOR operations."""
        def __init__(self, seed=1):
            self.state = seed & 0xFFFFFFFF
            if self.state == 0:
                self.state = 1

        def next(self):
            x = self.state
            x ^= (x << 13) & 0xFFFFFFFF
            x ^= (x >> 17)
            x ^= (x << 5) & 0xFFFFFFFF
            self.state = x
            return x

        def random(self):
            return self.next() / 0xFFFFFFFF

    # ── PRNG 2: Splitmix64-style (uses golden ratio!) ──
    class SplitMix:
        """Uses the golden ratio constant for state advancement."""
        GOLDEN = 0x9E3779B97F4A7C15  # 64-bit golden ratio constant

        def __init__(self, seed=0):
            self.state = seed & 0xFFFFFFFFFFFFFFFF

        def next(self):
            self.state = (self.state + self.GOLDEN) & 0xFFFFFFFFFFFFFFFF
            z = self.state
            z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
            z = z ^ (z >> 31)
            return z

        def random(self):
            return self.next() / 0xFFFFFFFFFFFFFFFF

    # ── PRNG 3: Linear Congruential (classic, weaker) ──
    class LCG:
        """The classic (but flawed) linear congruential generator."""
        def __init__(self, seed=1):
            self.state = seed

        def next(self):
            self.state = (1103515245 * self.state + 12345) & 0xFFFFFFFF
            return self.state

        def random(self):
            return self.next() / 0xFFFFFFFF

    # ── Quality Test: Frequency Distribution ──
    print("  ── Test 1: Distribution Uniformity ──")
    print("  Generate 100,000 values, check bucket distribution:\n")

    BUCKETS = 20
    N_SAMPLES = 100_000

    for name, prng in [("XorShift32", XorShift32(42)),
                       ("SplitMix64", SplitMix(42)),
                       ("LCG", LCG(42))]:
        counts = [0] * BUCKETS
        for _ in range(N_SAMPLES):
            val = prng.random()
            bucket = min(int(val * BUCKETS), BUCKETS - 1)
            counts[bucket] += 1

        expected = N_SAMPLES / BUCKETS
        chi_sq = sum((c - expected)**2 / expected for c in counts)
        min_c, max_c = min(counts), max(counts)
        deviation = (max_c - min_c) / expected * 100

        # Visual histogram
        bar_scale = 50 / max(counts)
        print(f"    {name} (χ²={chi_sq:.1f}, deviation={deviation:.1f}%):")
        for i in range(0, BUCKETS, 4):
            bar = "█" * int(counts[i] * bar_scale)
            print(f"      [{i/BUCKETS:.1f}-{(i+1)/BUCKETS:.2f}] {bar} {counts[i]}")
        print(f"      ... ({BUCKETS} buckets total, showing every 4th)")
        print()

    # ── Quality Test: Bit Avalanche ──
    print("  ── Test 2: Avalanche Effect ──")
    print("  Flip one input bit: how many output bits change?")
    print("  Ideal: 50% of bits flip (total chaos).\n")

    def test_avalanche(prng_class, bits=32):
        total_flips = 0
        total_bits = 0
        for seed in range(1000):
            a = prng_class(seed)
            out_a = a.next()
            for bit in range(min(bits, 20)):
                b = prng_class(seed ^ (1 << bit))
                out_b = b.next()
                diff = out_a ^ out_b
                flipped = bin(diff).count('1')
                total_flips += flipped
                total_bits += bits
        return total_flips / total_bits * 100

    for name, cls, bits in [("XorShift32", XorShift32, 32),
                            ("SplitMix64", SplitMix, 64),
                            ("LCG", LCG, 32)]:
        avalanche = test_avalanche(cls, bits)
        quality = "excellent" if abs(avalanche - 50) < 5 else \
                  "good" if abs(avalanche - 50) < 10 else "poor"
        bar = "█" * int(avalanche) + "░" * (50 - int(avalanche))
        print(f"    {name:>12}: {avalanche:.1f}% bits flip  [{bar}] ({quality})")

    # ── Speed Test ──
    print(f"\n  ── Test 3: Generation Speed ──\n")
    N_SPEED = 1_000_000

    for name, prng in [("XorShift32", XorShift32(42)),
                       ("SplitMix64", SplitMix(42)),
                       ("LCG", LCG(42)),
                       ("random.random", None)]:
        if prng is None:
            start = time.perf_counter()
            for _ in range(N_SPEED):
                random.random()
            elapsed = time.perf_counter() - start
        else:
            start = time.perf_counter()
            for _ in range(N_SPEED):
                prng.random()
            elapsed = time.perf_counter() - start
        print(f"    {name:>16}: {N_SPEED:,} values in {elapsed*1000:.0f}ms "
              f"({N_SPEED/elapsed/1e6:.1f}M/sec)")

    print("""
    ► XorShift: uses ONLY XOR and shifts — the same bitwise operations
      from the bit tricks demo. Three operations → full randomness.
    ► SplitMix: the golden ratio constant (0x9E3779B9's big brother)
      advances the state; bit-mixing scrambles the output.
    ► LCG has poor avalanche: changing one bit in the seed changes
      few output bits. This is why it fails statistical tests.
    ► This is the SAME bit-mixing principle as MurmurHash — and
      it traces directly back to the Carmack insight of exploiting
      how bits interact through integer operations.
    """)


# =============================================================================
#  APPLICATION 6: BLOOM FILTER
#  Space-efficient probabilistic membership testing
# =============================================================================
def app6_bloom_filter():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 6: BLOOM FILTER")
    print("  'Is this item in the set?' answered in constant time & space")
    print(SEPARATOR)

    print("""
    Bloom filters answer ONE question: "Have I seen this before?"
    They use bit arrays + multiple hash functions.

    False positives possible. False negatives IMPOSSIBLE.

    Used by: Chrome (malicious URL check), databases (skip disk reads),
    Bitcoin (lightweight wallet sync), spell checkers.
    """)

    class BloomFilter:
        """A Bloom filter using Fibonacci-style double hashing."""

        def __init__(self, expected_items, false_positive_rate=0.01):
            # Optimal size: -n*ln(p) / (ln(2))²
            self.size = int(-expected_items * math.log(false_positive_rate) / (math.log(2)**2))
            self.size = max(self.size, 64)
            # Optimal number of hash functions: (m/n) * ln(2)
            self.num_hashes = max(1, int(self.size / expected_items * math.log(2)))
            # Bit array stored as integers (SWAR principle!)
            self.words = [0] * ((self.size + 63) // 64)
            self.item_count = 0

        def _hashes(self, item):
            """Generate k hash values using double hashing (2 hashes → k)."""
            data = str(item).encode()
            h1 = int.from_bytes(hashlib.md5(data).digest()[:4], 'big')
            h2 = int.from_bytes(hashlib.md5(data).digest()[4:8], 'big')
            # Use the golden ratio trick to generate more hashes cheaply!
            GOLDEN = 0x9E3779B9
            for i in range(self.num_hashes):
                combined = (h1 + i * h2 + i * i * GOLDEN) & 0xFFFFFFFF
                yield combined % self.size

        def _set_bit(self, pos):
            word_idx = pos >> 6  # pos // 64
            bit_idx = pos & 63   # pos % 64  (power-of-2 trick!)
            self.words[word_idx] |= (1 << bit_idx)

        def _get_bit(self, pos):
            word_idx = pos >> 6
            bit_idx = pos & 63
            return (self.words[word_idx] >> bit_idx) & 1

        def add(self, item):
            for pos in self._hashes(item):
                self._set_bit(pos)
            self.item_count += 1

        def might_contain(self, item):
            return all(self._get_bit(pos) for pos in self._hashes(item))

        def stats(self):
            set_bits = sum(bin(w).count('1') for w in self.words)
            fill_rate = set_bits / self.size
            # Theoretical false positive rate
            theoretical_fp = (1 - math.exp(-self.num_hashes * self.item_count / self.size)) ** self.num_hashes
            return {
                'size_bits': self.size,
                'size_bytes': len(self.words) * 8,
                'num_hashes': self.num_hashes,
                'items': self.item_count,
                'set_bits': set_bits,
                'fill_rate': fill_rate,
                'theoretical_fp': theoretical_fp,
            }

    # ── Demo: URL safelist/blocklist ──
    print("  ── Demo: URL Blocklist (like Chrome's Safe Browsing) ──\n")

    # Create a Bloom filter for "dangerous" URLs
    N_DANGEROUS = 10_000
    bf = BloomFilter(N_DANGEROUS, false_positive_rate=0.001)

    # Add "dangerous" URLs
    dangerous_urls = [f"http://malware-{i}.evil.com/payload" for i in range(N_DANGEROUS)]
    for url in dangerous_urls:
        bf.add(url)

    stats = bf.stats()
    print(f"    Blocklist: {stats['items']:,} dangerous URLs")
    print(f"    Memory:    {stats['size_bytes']:,} bytes ({stats['size_bytes']/1024:.1f} KB)")
    print(f"    Hashes:    {stats['num_hashes']} per lookup")
    print(f"    Fill rate: {stats['fill_rate']:.1%}")
    naive_memory = sum(len(url) for url in dangerous_urls)
    print(f"    vs storing URLs: ~{naive_memory:,} bytes ({naive_memory/1024:.0f} KB)")
    print(f"    Compression:     {stats['size_bytes']/naive_memory:.1%} of original size!")

    # Test accuracy
    print(f"\n    Testing known dangerous URLs...")
    true_positives = sum(1 for url in dangerous_urls[:1000] if bf.might_contain(url))
    print(f"    Detected: {true_positives}/1000 (should be 1000 — no false negatives!)")

    print(f"\n    Testing safe URLs...")
    safe_urls = [f"http://safe-site-{i}.com/page" for i in range(100_000)]
    false_positives = sum(1 for url in safe_urls if bf.might_contain(url))
    empirical_fp = false_positives / len(safe_urls)
    print(f"    False positives: {false_positives}/{len(safe_urls):,} ({empirical_fp:.4%})")
    print(f"    Target rate:     0.1000%")
    print(f"    Theoretical:     {stats['theoretical_fp']:.4%}")

    # Speed test
    print(f"\n    Lookup speed:")
    start = time.perf_counter()
    for url in safe_urls:
        bf.might_contain(url)
    elapsed = time.perf_counter() - start
    print(f"    {len(safe_urls):,} lookups in {elapsed*1000:.0f}ms "
          f"({len(safe_urls)/elapsed/1e6:.1f}M lookups/sec)")

    print("""
    ► The Bloom filter uses BIT arrays — the same SWAR principle
      from our bit tricks demo (packing information into integer bits).
    ► The hash functions use the golden ratio constant for cheap
      generation of multiple independent hashes from just two.
    ► Bit positions use >> 6 and & 63 instead of / 64 and % 64 —
      power-of-2 bit tricks for fast indexing.
    ► 10,000 URLs stored in 18 KB instead of 440+ KB — all with
      a guaranteed false negative rate of ZERO.
    """)


# =============================================================================
#  APPLICATION 7: COMPRESSION
#  Using bit-level tricks for actual data compression
# =============================================================================
def app7_compression():
    print(f"\n{SEPARATOR}")
    print("  APPLICATION 7: BIT-LEVEL COMPRESSION")
    print("  Packing data tighter using bit manipulation")
    print(SEPARATOR)

    print("""
    Real compression algorithms (LZ4, zstd, DEFLATE) heavily use
    bit manipulation. Here are two practical techniques:
    """)

    # ── Variable-Length Integer Encoding (VarInt) ──
    print("  ── Technique 1: Variable-Length Integers (VarInt) ──\n")
    print("  Used by: Protocol Buffers, SQLite, Git, UTF-8\n")
    print("  Idea: small numbers use fewer bytes. The high bit of")
    print("  each byte signals 'more bytes follow' (1) or 'done' (0).\n")

    def encode_varint(n):
        """Encode an integer using variable-length encoding."""
        result = []
        while n > 0x7F:
            result.append((n & 0x7F) | 0x80)  # 7 data bits + continuation bit
            n >>= 7
        result.append(n & 0x7F)
        return bytes(result)

    def decode_varint(data):
        """Decode a variable-length integer."""
        result = 0
        shift = 0
        for byte in data:
            result |= (byte & 0x7F) << shift
            if not (byte & 0x80):
                break
            shift += 7
        return result

    test_nums = [0, 1, 127, 128, 255, 300, 16384, 100000, 1000000, 2**32-1]
    print(f"  {'Value':>12} {'Fixed (4B)':>12} {'VarInt':>10} {'Savings':>9} {'Encoded bytes':>20}")
    print(f"  {'─'*12} {'─'*12} {'─'*10} {'─'*9} {'─'*20}")
    for n in test_nums:
        encoded = encode_varint(n)
        decoded = decode_varint(encoded)
        saving = (1 - len(encoded)/4) * 100
        hex_bytes = " ".join(f"{b:02X}" for b in encoded)
        assert decoded == n
        print(f"  {n:>12,} {'4 bytes':>12} {len(encoded):>7} B  {saving:>7.0f}%  {hex_bytes:>20}")

    # Show total savings on realistic data
    random.seed(42)
    # Simulate a dataset of mostly-small values (like database row IDs, counters)
    dataset = [random.randint(0, 127) for _ in range(7000)] + \
              [random.randint(128, 16383) for _ in range(2000)] + \
              [random.randint(16384, 1000000) for _ in range(1000)]
    random.shuffle(dataset)

    fixed_size = len(dataset) * 4
    varint_size = sum(len(encode_varint(n)) for n in dataset)
    print(f"\n  On 10,000 mixed integers:")
    print(f"    Fixed 32-bit: {fixed_size:>8,} bytes")
    print(f"    VarInt:       {varint_size:>8,} bytes")
    print(f"    Savings:      {(1-varint_size/fixed_size)*100:.1f}%")

    # ── Delta + Zigzag Encoding ──
    print("\n  ── Technique 2: Delta + Zigzag Encoding ──\n")
    print("  For sorted/sequential data, store DIFFERENCES instead of values.")
    print("  Zigzag maps signed→unsigned: 0→0, -1→1, 1→2, -2→3, 2→4, ...")
    print("  This makes small negatives small positives → VarInt-friendly.\n")

    def zigzag_encode(n):
        """Map signed int to unsigned: small magnitude → small value."""
        return (n << 1) ^ (n >> 31)  # Bit tricks! Shift + XOR

    def zigzag_decode(n):
        """Reverse zigzag encoding: unsigned back to signed."""
        return (n >> 1) ^ -(n & 1)  # Reverse: shift + mask + XOR

    def delta_encode(values):
        """Store differences between consecutive values instead of absolutes.

        Sorted or slowly-changing data becomes small deltas, which compress
        much better with VarInt encoding.
        """
        result = [values[0]]
        for i in range(1, len(values)):
            result.append(values[i] - values[i-1])
        return result

    # Example: timestamps (sorted, close together)
    timestamps = sorted([1707350400 + random.randint(0, 86400) for _ in range(10)])

    print(f"  {'Timestamp':>14} {'Delta':>10} {'Zigzag':>10} {'VarInt bytes':>14}")
    print(f"  {'─'*14} {'─'*10} {'─'*10} {'─'*14}")

    deltas = delta_encode(timestamps)
    total_raw = 0
    total_compressed = 0
    for i, (ts, delta) in enumerate(zip(timestamps, deltas)):
        zz = zigzag_encode(delta)
        vb = len(encode_varint(zz))
        total_raw += 4
        total_compressed += vb
        if i == 0:
            print(f"  {ts:>14,} {'(base)':>10} {zz:>10,} {vb:>14}")
        else:
            print(f"  {ts:>14,} {delta:>10,} {zz:>10,} {vb:>14}")

    print(f"\n  10 timestamps: {total_raw} bytes → {total_compressed} bytes "
          f"({(1-total_compressed/total_raw)*100:.0f}% savings)")

    print("""
    ► VarInt uses the HIGH BIT as a continuation flag — a mini
      "Conway marker" that says "keep reading" or "stop here."
    ► Zigzag encoding uses the SAME bit tricks as branchless abs():
      arithmetic shift to create a mask, XOR to conditionally negate.
    ► These exact techniques are used by Protocol Buffers (Google),
      Apache Parquet, Apache Arrow, and most columnar databases.
    ► All roads lead back to the same principle: exploit the
      structure of binary representation.
    """)


# =============================================================================
#  SUMMARY: THE TOOLKIT AT A GLANCE
# =============================================================================
def summary():
    print(f"\n{SEPARATOR}")
    print("  SUMMARY: YOUR PRACTICAL TOOLKIT")
    print(SEPARATOR)
    print("""
    ┌────────────────────────────┬──────────────────────────────────┐
    │ APPLICATION                │ KEY TECHNIQUE                    │
    ├────────────────────────────┼──────────────────────────────────┤
    │ 1. Fast Math Library       │ Carmack bit-reinterpretation     │
    │    √x, log, pow, sigmoid  │ + Newton refinement              │
    ├────────────────────────────┼──────────────────────────────────┤
    │ 2. Spatial Index           │ Morton codes (bit interleaving)  │
    │    2D nearest-neighbor     │ Z-order curve for locality       │
    ├────────────────────────────┼──────────────────────────────────┤
    │ 3. Data Steganography      │ LSB embedding (Carmack) +        │
    │    Hidden messages         │ Mixed-radix (Conway)             │
    ├────────────────────────────┼──────────────────────────────────┤
    │ 4. Hash Table              │ Fibonacci hashing (golden ratio) │
    │    Fast key-value store    │ Magic constant 0x9E3779B9        │
    ├────────────────────────────┼──────────────────────────────────┤
    │ 5. PRNG                    │ XorShift + bit mixing            │
    │    Random numbers          │ Avalanche from shift/XOR/multiply│
    ├────────────────────────────┼──────────────────────────────────┤
    │ 6. Bloom Filter            │ Bit arrays + multi-hashing       │
    │    Membership testing      │ SWAR-style bit packing           │
    ├────────────────────────────┼──────────────────────────────────┤
    │ 7. Compression             │ VarInt + zigzag + delta encoding │
    │    Data size reduction     │ Bit flags as Conway-style markers│
    └────────────────────────────┴──────────────────────────────────┘

    Every one of these traces back to the same insight Carmack had
    in 1999 and Conway formalized mathematically:

        The representation of data IS a tool, not just a container.

    The bit pattern of a float is a logarithm.
    The digit sequence of a number is a message channel.
    The high bit of a byte is a continuation flag.
    The LSB of a sensor reading is a steganographic carrier.

    Once you see it, you see it everywhere.
    """)


# =============================================================================
# RUN
# =============================================================================
if __name__ == "__main__":
    print("\n" + "█" * 72)
    print("█  PRACTICAL APPLICATIONS TOOLKIT                                    █")
    print("█  Real tools built from bit-trick principles                        █")
    print("█" * 72)

    app1_fast_math()
    app2_spatial_index()
    app3_steganography()
    app4_hash_table()
    app5_prng()
    app6_bloom_filter()
    app7_compression()
    summary()
