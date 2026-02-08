# Exploring: From FISR to Conway and Beyond

**How 16 lines of C from a 1999 game engine connect to error correction, cryptography, information theory, and distributed systems.**

```c
i  = * ( long * ) &y;           // evil floating point bit level hacking
i  = 0x5f3759df - ( i >> 1 );   // what the fuck?
```

This repo starts with [Carmack's Fast Inverse Square Root](https://en.wikipedia.org/wiki/Fast_inverse_square_root) and follows one idea as far as it goes:

> **The representation of data has structure. That structure is a tool.**

Each script is self-contained, uses only the Python standard library, and is meant to be read as much as run.

## The Scripts

Run them in order for the best experience, or jump to whatever catches your eye.

### 1. [`bit_tricks_demo.py`](bit_tricks_demo.py) — Seeing the Matrix

Starts with how floats are stored in memory, then builds outward into the tricks that fall out of that structure.

**Topics:** IEEE 754 internals · generalized fast-power hack · XOR swap · Kernighan bit count · branchless min/max/clamp · Morton codes (Z-order curves) · Murmur hash mixing · SWAR (SIMD Within A Register) · De Bruijn sequences

### 2. [`conway_base13_deep_dive.py`](conway_base13_deep_dive.py) — Hidden Channels

Conway's Base-13 function does something "impossible": it hits every real value on every interval. The trick is the same as Carmack's — reinterpret what the digits *mean*.

**Topics:** base-13 encoding · Conway's function (constructive proof) · the Carmack–Conway connection · steganography via digit reinterpretation · mixed-radix encoding · file format parallels · generalized Conway functions

### 3. [`practical_applications.py`](practical_applications.py) — Tools That Work

Seven benchmarked, working implementations built from the principles in the first two scripts.

| # | Application | What it demonstrates |
|---|---|---|
| 1 | Fast math library | `rsqrt`, `sqrt`, `log2`, `pow`, `sigmoid` via bit hacks |
| 2 | Spatial index | Morton-code search — **123× faster** than brute force |
| 3 | Data steganography | Hide messages in float LSBs and integer digits |
| 4 | Fibonacci hash table | Golden-ratio hashing — **7× lower variance** than naive |
| 5 | PRNG suite | XorShift, SplitMix, LCG with quality metrics |
| 6 | Bloom filter | 10K items in 18 KB, 0.09% false positive rate |
| 7 | Bit-level compression | VarInt + zigzag + delta encoding — **65% savings** |

### 4. [`deeper_foundations.py`](deeper_foundations.py) — The Infrastructure

The same XOR/shift/mask operations underpin the systems that protect, compress, encrypt, and distribute all digital data.

**Topics:** Hamming codes (error correction) · Gray codes · CRC (polynomial arithmetic over GF(2)) · Shannon entropy & Huffman coding · Galois fields GF(2⁸) & Reed-Solomon codes · Zobrist hashing (chess engines) · consistent hashing (distributed systems)

### 5. [`the_full_pipeline.py`](the_full_pipeline.py) — The Capstone

Chains four techniques into one end-to-end pipeline that compresses, protects, verifies, hides, corrupts, and perfectly recovers a message.

```
Message → Huffman compress → CRC-32 checksum → Hamming protect → LSB stego hide
    ⚡ 13 bit errors injected
Extract → Hamming correct → CRC verify → Huffman decompress → ✓ Original message
```

Every stage pulls from a different chapter of this repo, demonstrating how these techniques compose in the real world — the same pipeline your phone runs in microseconds over WiFi.

### Reference

[`fisr.txt`](fisr.txt) — The original `Q_rsqrt` function that started it all.

## Running

Python 3.10+ required. No external packages.

```bash
python bit_tricks_demo.py
python conway_base13_deep_dive.py
python practical_applications.py
python deeper_foundations.py
python the_full_pipeline.py
```

Pre-generated output is in the [`output/`](output/) folder if you just want to read the results.

## The Connection Map

Every topic in this repo traces back to the same starting point:

```
Carmack's 0x5f3759df
    │
    ├── IEEE 754 bit reinterpretation
    │     ├── Fast math library (√x, log, pow, sigmoid)
    │     ├── LSB steganography
    │     └── SWAR pixel blending
    │
    ├── Magic constants from number theory
    │     ├── 0x9E3779B9  (golden ratio → Fibonacci hash)
    │     ├── 0x077CB531  (De Bruijn → bit position)
    │     ├── 0x04C11DB7  (CRC-32 polynomial)
    │     └── 0x11B       (GF(2⁸) → AES, Reed-Solomon)
    │
    ├── XOR / shift / mask operations
    │     ├── Gray codes          ├── Zobrist hashing
    │     ├── XorShift PRNG       ├── Hamming codes
    │     └── CRC polynomials     └── Galois field arithmetic
    │
    ├── Representation as hidden channel (Conway)
    │     ├── Huffman coding      ├── VarInt encoding
    │     ├── File format magic   └── Mixed-radix steganography
    │
    └── Hash-based data structures
          ├── Bloom filters       ├── Morton codes
          └── Consistent hashing (distributed systems)
```

## License

[MIT](LICENSE)
