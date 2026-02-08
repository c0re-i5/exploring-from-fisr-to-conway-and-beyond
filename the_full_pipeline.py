"""
=============================================================================
  THE FULL PIPELINE
  One message through every technique — compression, error correction,
  integrity verification, steganography, and recovery
=============================================================================

  In the real world, these techniques don't exist in isolation.
  When you send a text, load a webpage, or scan a QR code, your data
  passes through a pipeline remarkably similar to this one:

      Message
        │
        ▼
      COMPRESS    (Huffman coding — information theory)
        │
        ▼
      PROTECT     (Hamming codes — error correction)
        │
        ▼
      VERIFY      (CRC — integrity check)
        │
        ▼
      HIDE        (LSB steganography — bit manipulation)
        │
        ▼
      ... channel noise / transmission / storage ...
        │
        ▼
      EXTRACT     (reverse steganography)
        │
        ▼
      VERIFY      (CRC check — detect corruption)
        │
        ▼
      CORRECT     (Hamming decode — fix errors)
        │
        ▼
      DECOMPRESS  (Huffman decode)
        │
        ▼
      Original Message ✓

  Each stage uses a technique from a different script in this repo.
  Zero external dependencies. Python 3.10+ standard library only.
"""

import struct
import random
import math
from collections import Counter

SEPARATOR = "=" * 72
SUBSEP = "─" * 72


# =============================================================================
#  STAGE 1: HUFFMAN COMPRESSION
#  (from deeper_foundations.py, Chapter 4)
# =============================================================================

class HuffmanNode:
    """Node in a Huffman tree. Leaves carry a byte value; internal nodes branch."""
    def __init__(self, char=None, freq=0, left=None, right=None):
        self.char = char
        self.freq = freq
        self.left = left
        self.right = right


def huffman_build(data):
    """Build a Huffman tree and return {byte: bit_string} codes."""
    counts = Counter(data)
    nodes = [HuffmanNode(char=ch, freq=f) for ch, f in counts.items()]

    if len(nodes) == 1:
        return {nodes[0].char: "0"}

    while len(nodes) > 1:
        nodes.sort(key=lambda n: n.freq)
        left, right = nodes.pop(0), nodes.pop(0)
        parent = HuffmanNode(freq=left.freq + right.freq, left=left, right=right)
        nodes.append(parent)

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


def huffman_encode(data, codes):
    """Compress bytes into a bit string using Huffman codes."""
    return "".join(codes[b] for b in data)


def huffman_decode(bit_string, codes):
    """Decompress a Huffman-encoded bit string back to bytes."""
    reverse = {code: byte for byte, code in codes.items()}
    result = []
    buffer = ""
    for bit in bit_string:
        buffer += bit
        if buffer in reverse:
            result.append(reverse[buffer])
            buffer = ""
    return bytes(result)


# =============================================================================
#  STAGE 2: HAMMING ERROR CORRECTION
#  (from deeper_foundations.py, Chapter 1)
# =============================================================================

def is_power_of_2(n):
    """Check if n is a power of 2 using the classic bit trick."""
    return n > 0 and (n & (n - 1)) == 0


def hamming_encode_block(data_bits):
    """Encode a block of data bits with Hamming parity bits.

    Parity bits go at power-of-2 positions (1, 2, 4, 8...).
    Each parity bit covers positions whose binary representation
    has a 1 in that parity bit's position.
    """
    m = len(data_bits)
    r = 0
    while (1 << r) < m + r + 1:
        r += 1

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
            if i & parity_pos:
                parity ^= codeword[i]
        codeword[parity_pos] = parity

    return codeword[1:]  # return 0-indexed


def hamming_decode_block(received):
    """Decode a Hamming block, correcting up to 1 bit error.

    The syndrome (XOR of all failing parity checks) gives the
    exact position of the error — the same De Bruijn-style trick
    of encoding position information in binary.
    """
    n = len(received)
    codeword = [0] + list(received)  # 1-indexed

    r = 0
    while (1 << r) <= n:
        r += 1

    # Calculate syndrome
    syndrome = 0
    for p in range(r):
        parity_pos = 1 << p
        parity = 0
        for i in range(1, n + 1):
            if i & parity_pos:
                parity ^= codeword[i]
        if parity:
            syndrome |= parity_pos

    # Correct error if found
    if 0 < syndrome <= n:
        codeword[syndrome] ^= 1

    # Extract data bits (skip power-of-2 positions)
    data = []
    for i in range(1, n + 1):
        if not is_power_of_2(i):
            data.append(codeword[i])

    return data, syndrome


def hamming_encode_stream(bits):
    """Encode a bit stream in 8-bit Hamming blocks (8 data → 12 total)."""
    blocks = []
    for i in range(0, len(bits), 8):
        block = bits[i:i+8]
        if len(block) < 8:
            block = block + [0] * (8 - len(block))  # pad last block
        blocks.append(hamming_encode_block(block))
    return blocks


def hamming_decode_stream(blocks):
    """Decode a stream of Hamming blocks, correcting errors along the way."""
    bits = []
    corrections = 0
    for block in blocks:
        decoded, syndrome = hamming_decode_block(block)
        bits.extend(decoded)
        if syndrome > 0:
            corrections += 1
    return bits, corrections


# =============================================================================
#  STAGE 3: CRC INTEGRITY CHECK
#  (from deeper_foundations.py, Chapter 3)
# =============================================================================

CRC32_POLY = 0x04C11DB7  # The same polynomial used by Ethernet, ZIP, PNG


def crc32_compute(data_bytes):
    """Compute CRC-32 using bitwise XOR polynomial division.

    The polynomial 0x04C11DB7 guarantees detection of all single-bit,
    double-bit, and odd-bit errors, plus all bursts ≤ 32 bits.
    """
    crc = 0
    for byte in data_bytes:
        crc ^= byte << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ CRC32_POLY) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


# =============================================================================
#  STAGE 4: LSB STEGANOGRAPHY
#  (from practical_applications.py, Application 3)
# =============================================================================

def float_to_int(f):
    """Reinterpret a float's raw IEEE 754 bits as a 32-bit integer."""
    return struct.unpack('>I', struct.pack('>f', f))[0]


def int_to_float(i):
    """Reinterpret a 32-bit unsigned integer's bits as a float."""
    return struct.unpack('>f', struct.pack('>I', i))[0]


def stego_hide(cover_floats, bits):
    """Hide a stream of bits in the LSBs of float values.

    Each float carries 1 hidden bit in its least-significant mantissa bit.
    The distortion is ~10⁻⁷ — invisible to any observer checking the values.
    """
    stego = list(cover_floats)
    for i, bit in enumerate(bits):
        if i >= len(stego):
            break
        int_val = float_to_int(stego[i])
        int_val = (int_val & ~1) | bit  # clear LSB, set to our bit
        stego[i] = int_to_float(int_val)
    return stego


def stego_extract(stego_floats, num_bits):
    """Extract hidden bits from the LSBs of float values."""
    bits = []
    for i in range(min(num_bits, len(stego_floats))):
        int_val = float_to_int(stego_floats[i])
        bits.append(int_val & 1)
    return bits


# =============================================================================
#  HELPERS
# =============================================================================

def bits_to_bytes(bits):
    """Pack a list of 0/1 values into bytes."""
    result = []
    for i in range(0, len(bits), 8):
        byte = 0
        for j in range(8):
            if i + j < len(bits):
                byte = (byte << 1) | bits[i + j]
            else:
                byte = byte << 1
        result.append(byte)
    return bytes(result)


def bytes_to_bits(data):
    """Unpack bytes into a list of 0/1 values."""
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def flatten_blocks(blocks):
    """Flatten a list of Hamming blocks into a single bit list."""
    return [bit for block in blocks for bit in block]


def unflatten_blocks(bits, block_size=12):
    """Split a flat bit list back into Hamming blocks."""
    return [bits[i:i+block_size] for i in range(0, len(bits), block_size)]


# =============================================================================
#  THE PIPELINE
# =============================================================================

def run_pipeline():
    print("\n" + "█" * 72)
    print("█  THE FULL PIPELINE                                                █")
    print("█  One message through compression, protection, verification & hiding█")
    print("█" * 72)

    MESSAGE = "The representation of data is itself a tool. - Carmack/Conway/Shannon"

    print(f"\n{SEPARATOR}")
    print("  ORIGINAL MESSAGE")
    print(SEPARATOR)
    print(f'\n    "{MESSAGE}"')
    print(f"    {len(MESSAGE)} characters, {len(MESSAGE) * 8} bits")

    # ═════════════════════════════════════════════════════════════════════════
    #  STAGE 1: COMPRESS (Huffman)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  STAGE 1: COMPRESS — Huffman Coding")
    print(f"  (Shannon's insight: frequent symbols get shorter codes)")
    print(SEPARATOR)

    message_bytes = MESSAGE.encode('ascii')
    codes = huffman_build(message_bytes)
    compressed_bits_str = huffman_encode(message_bytes, codes)
    compressed_bits = [int(b) for b in compressed_bits_str]

    original_bits = len(message_bytes) * 8
    entropy = -sum(
        (c / len(message_bytes)) * math.log2(c / len(message_bytes))
        for c in Counter(message_bytes).values()
    )

    print(f"\n    Original:       {original_bits} bits ({len(message_bytes)} bytes)")
    print(f"    Compressed:     {len(compressed_bits)} bits ({math.ceil(len(compressed_bits)/8)} bytes)")
    print(f"    Ratio:          {len(compressed_bits)/original_bits*100:.1f}%")
    print(f"    Shannon limit:  {entropy:.2f} bits/symbol ({int(entropy * len(message_bytes))} bits total)")
    print(f"    Efficiency:     {entropy * len(message_bytes) / len(compressed_bits) * 100:.1f}% of theoretical optimum")

    # Show top 5 codes
    sorted_codes = sorted(codes.items(), key=lambda x: len(x[1]))
    print(f"\n    Top 5 Huffman codes:")
    for byte_val, code in sorted_codes[:5]:
        ch = chr(byte_val)
        count = Counter(message_bytes)[byte_val]
        print(f"      '{ch}' → {code:>12} ({len(code)} bits, appears {count}×)")

    # ═════════════════════════════════════════════════════════════════════════
    #  STAGE 2: VERIFY (CRC — computed BEFORE Hamming so it gets protected)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  STAGE 2: VERIFY — CRC-32 Integrity Check")
    print(f"  (Polynomial 0x04C11DB7 — same as Ethernet, ZIP, PNG)")
    print(f"  (Computed before Hamming so the CRC itself gets error-protected)")
    print(SEPARATOR)

    # Pack compressed bits into bytes, compute CRC, append it
    compressed_bytes = bits_to_bytes(compressed_bits)
    compressed_byte_count = math.ceil(len(compressed_bits) / 8)
    crc = crc32_compute(compressed_bytes)
    crc_bytes = crc.to_bytes(4, 'big')
    data_with_crc = compressed_bytes + crc_bytes

    # Convert back to bits for Hamming input
    data_with_crc_bits = bytes_to_bits(data_with_crc)

    print(f"\n    Compressed data: {compressed_byte_count} bytes")
    print(f"    CRC-32:          0x{crc:08X}")
    print(f"    With CRC:        {len(data_with_crc)} bytes (data + 4-byte CRC)")
    print(f"    Detects:         all 1-bit, 2-bit, odd-bit errors; all bursts ≤ 32 bits")

    # ═════════════════════════════════════════════════════════════════════════
    #  STAGE 3: PROTECT (Hamming — protects both data AND CRC)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  STAGE 3: PROTECT — Hamming Error Correction")
    print(f"  (Parity bits at power-of-2 positions reveal error locations)")
    print(f"  (Protects the entire payload including the CRC)")
    print(SEPARATOR)

    hamming_blocks = hamming_encode_stream(data_with_crc_bits)
    protected_bits = flatten_blocks(hamming_blocks)

    num_blocks = len(hamming_blocks)
    overhead = len(protected_bits) - len(data_with_crc_bits)
    print(f"\n    Input:          {len(data_with_crc_bits)} bits (compressed data + CRC)")
    print(f"    Hamming blocks: {num_blocks} blocks of 12 bits (8 data + 4 parity)")
    print(f"    Protected:      {len(protected_bits)} bits (+{overhead} parity bits)")
    print(f"    Overhead:       {overhead/len(data_with_crc_bits)*100:.1f}%")
    print(f"    Can correct:    {num_blocks} independent single-bit errors")

    # ═════════════════════════════════════════════════════════════════════════
    #  STAGE 4: HIDE (Steganography)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  STAGE 4: HIDE — LSB Steganography")
    print(f"  (Carmack's bit reinterpretation — hide data in float mantissa LSBs)")
    print(SEPARATOR)

    # Generate "innocent" sensor data as cover
    random.seed(42)
    num_floats_needed = len(protected_bits) + 32  # +32 for length header
    cover_data = [random.uniform(20.0, 30.0) for _ in range(num_floats_needed + 100)]

    # Encode: length header (16 bits for num Hamming blocks) + protected bits
    length_header = [(num_blocks >> i) & 1 for i in range(15, -1, -1)]
    all_hidden_bits = length_header + protected_bits

    stego_data = stego_hide(cover_data, all_hidden_bits)

    # Measure distortion
    total_distortion = sum(
        abs(a - b) for a, b in zip(cover_data[:len(all_hidden_bits)], stego_data[:len(all_hidden_bits)])
    )
    avg_distortion = total_distortion / len(all_hidden_bits) if all_hidden_bits else 0
    max_distortion = max(
        abs(a - b) for a, b in zip(cover_data[:len(all_hidden_bits)], stego_data[:len(all_hidden_bits)])
    )

    print(f"\n    Cover data:     {len(cover_data)} 'temperature readings' (20-30°C)")
    print(f"    Hidden payload: {len(all_hidden_bits)} bits across {len(all_hidden_bits)} floats")
    print(f"    Avg distortion: {avg_distortion:.2e} per reading")
    print(f"    Max distortion: {max_distortion:.2e} per reading")
    print(f"\n    Sample readings (original → stego):")
    for i in range(5):
        print(f"      #{i}: {cover_data[i]:.10f} → {stego_data[i]:.10f}")

    # ═════════════════════════════════════════════════════════════════════════
    #  SIMULATE CHANNEL NOISE
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  ⚡ SIMULATING TRANSMISSION ERRORS")
    print(f"  (Flipping random bits — each Hamming block can fix 1 error)")
    print(SEPARATOR)

    # Inject exactly 1 error per targeted Hamming block.
    # The hidden stream is: [16-bit header] [block0: 12 bits] [block1: 12 bits] ...
    # We only corrupt bits inside the Hamming blocks, not the header.
    random.seed(99)
    header_len = 16
    num_errors_target = num_blocks // 3  # corrupt ~1/3 of blocks
    target_blocks = random.sample(range(num_blocks), num_errors_target)

    noisy_stego = list(stego_data)
    error_positions = []
    for blk in target_blocks:
        # Pick a random bit within this 12-bit block
        bit_in_block = random.randint(0, 11)
        pos = header_len + blk * 12 + bit_in_block
        error_positions.append(pos)
        int_val = float_to_int(noisy_stego[pos])
        int_val ^= 1  # flip the LSB (our hidden bit)
        noisy_stego[pos] = int_to_float(int_val)

    num_errors = len(error_positions)
    print(f"\n    Errors injected: {num_errors} bit flips (1 per targeted Hamming block)")
    print(f"    Blocks hit:      {num_errors} of {num_blocks} ({num_errors/num_blocks*100:.0f}%)")
    print(f"    Header safe:     ✓ (length header was not corrupted)")

    # ═════════════════════════════════════════════════════════════════════════
    #  RECOVERY STAGE 1: EXTRACT (Reverse Steganography)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  RECOVERY STAGE 1: EXTRACT — Reverse Steganography")
    print(SEPARATOR)

    # Extract length header (number of Hamming blocks)
    extracted_header = stego_extract(noisy_stego, 16)
    extracted_num_blocks = 0
    for bit in extracted_header:
        extracted_num_blocks = (extracted_num_blocks << 1) | bit

    # Extract all Hamming-protected bits
    total_protected_bits = extracted_num_blocks * 12
    extracted_protected_bits = stego_extract(noisy_stego[16:], total_protected_bits)

    print(f"\n    Extracted blocks: {extracted_num_blocks}")
    print(f"    Extracted bits:   {len(extracted_protected_bits)}")

    # ═════════════════════════════════════════════════════════════════════════
    #  RECOVERY STAGE 2: CORRECT (Hamming decode)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  RECOVERY STAGE 2: CORRECT — Hamming Error Correction")
    print(SEPARATOR)

    received_blocks = unflatten_blocks(extracted_protected_bits, block_size=12)
    corrected_bits, corrections = hamming_decode_stream(received_blocks)

    print(f"\n    Hamming blocks:  {len(received_blocks)}")
    print(f"    Errors found:    {corrections} blocks had errors")
    print(f"    Errors fixed:    {corrections} (Hamming corrects all single-bit errors)")

    # ═════════════════════════════════════════════════════════════════════════
    #  RECOVERY STAGE 3: VERIFY (CRC after correction)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  RECOVERY STAGE 3: VERIFY — CRC-32 After Correction")
    print(SEPARATOR)

    # Reconstruct bytes from corrected bits
    # The corrected data is: [compressed bytes] [4-byte CRC]
    corrected_all_bytes = bits_to_bytes(corrected_bits)
    # We know the CRC is the last 4 bytes
    corrected_data_bytes = corrected_all_bytes[:compressed_byte_count]
    corrected_crc_bytes = corrected_all_bytes[compressed_byte_count:compressed_byte_count + 4]
    received_crc = int.from_bytes(corrected_crc_bytes, 'big')
    computed_crc = crc32_compute(corrected_data_bytes)

    print(f"\n    Received CRC:   0x{received_crc:08X}")
    print(f"    Computed CRC:   0x{computed_crc:08X}")
    crc_ok = received_crc == computed_crc
    print(f"    Match:          {'✓ Data integrity confirmed!' if crc_ok else '✗ Still corrupted'}")

    # ═════════════════════════════════════════════════════════════════════════
    #  RECOVERY STAGE 4: DECOMPRESS (Huffman decode)
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  RECOVERY STAGE 4: DECOMPRESS — Huffman Decode")
    print(SEPARATOR)

    # Reconstruct the compressed bit string from corrected data bits
    corrected_data_bit_list = bytes_to_bits(corrected_data_bytes)
    corrected_bit_string = "".join(str(b) for b in corrected_data_bit_list[:len(compressed_bits)])
    recovered_bytes = huffman_decode(corrected_bit_string, codes)
    recovered_message = recovered_bytes.decode('ascii', errors='replace')

    match = recovered_message == MESSAGE
    print(f'\n    Recovered: "{recovered_message}"')
    print(f'    Original:  "{MESSAGE}"')
    print(f"    Match:     {'✓ PERFECT RECOVERY!' if match else '✗ Mismatch'}")

    # ═════════════════════════════════════════════════════════════════════════
    #  SUMMARY
    # ═════════════════════════════════════════════════════════════════════════
    print(f"\n{SEPARATOR}")
    print("  THE FULL JOURNEY")
    print(SEPARATOR)

    print(f"""
    ┌─────────────────────────────────────────────────────────────────┐
    │                                                                 │
    │  "{MESSAGE[:50]}..."│
    │                                                                 │
    │  Step 1 — COMPRESS (Huffman)                                    │
    │    {original_bits} bits → {len(compressed_bits)} bits ({len(compressed_bits)/original_bits*100:.0f}% of original)                          │
    │    Technique: frequency-based variable-length codes              │
    │                                                                 │
    │  Step 2 — VERIFY (CRC-32)                                       │
    │    Attached 0x{crc:08X} (4 bytes)                               │
    │    Technique: polynomial division over GF(2)                     │
    │                                                                 │
    │  Step 3 — PROTECT (Hamming)                                     │
    │    {len(data_with_crc_bits)} bits → {len(protected_bits)} bits (+{overhead} parity bits)                      │
    │    Technique: parity at power-of-2 positions                     │
    │                                                                 │
    │  Step 4 — HIDE (LSB Steganography)                              │
    │    Hidden in {len(all_hidden_bits)} "temperature readings"                       │
    │    Technique: Carmack-style bit reinterpretation                 │
    │                                                                 │
    │  ⚡ {num_errors} bit errors injected during "transmission"             │
    │                                                                 │
    │  Recovery:                                                       │
    │    EXTRACT  → pulled {len(extracted_protected_bits)} bits from sensor readings         │
    │    CORRECT  → Hamming fixed {corrections} block errors                      │
    │    VERIFY   → CRC confirmed: {'integrity restored' if crc_ok else 'FAILED'}                     │
    │    DECODE   → {'original message recovered perfectly' if match else 'RECOVERY FAILED'}             │
    │                                                                 │
    └─────────────────────────────────────────────────────────────────┘

    Every step used techniques from this repo:
      • Huffman coding      → deeper_foundations.py, Chapter 4
      • Hamming codes       → deeper_foundations.py, Chapter 1
      • CRC-32              → deeper_foundations.py, Chapter 3
      • LSB steganography   → practical_applications.py, App 3
      • Bit reinterpretation → bit_tricks_demo.py, Part 1

    In real systems, your phone does all of this in microseconds:
      • WiFi uses LDPC codes (Hamming's descendant)
      • HTTPS uses AES (built on GF(2⁸) from Chapter 5)
      • JPEG/PNG use Huffman coding
      • TCP uses checksums (CRC's cousin)
      • CDNs use consistent hashing (Chapter 7) to route your data

    It's all the same idea, from the same 16 lines of C:
    the representation of data has structure, and that
    structure is a tool.
    """)


# =============================================================================
# RUN
# =============================================================================
if __name__ == "__main__":
    run_pipeline()
