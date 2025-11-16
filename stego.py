"""Adaptive DCT-LSB Steganography Encoder – True Adaptive Version"""
from __future__ import annotations

import math
from typing import List, Tuple

import numpy as np
from PIL import Image

BLOCK_SIZE = 8
SIGNATURE = b"ADAPT-LSB"
SIGNATURE_BITS = [int(bit) for bit in "".join(f"{byte:08b}" for byte in SIGNATURE)]
SIGNATURE_BITS_LEN = len(SIGNATURE_BITS)


# ---------------------------------------------------------
# DCT MATRIX
# ---------------------------------------------------------
def _build_dct_matrix(block_size: int = BLOCK_SIZE) -> np.ndarray:
    matrix = np.zeros((block_size, block_size))
    factor = math.pi / (2 * block_size)
    for i in range(block_size):
        alpha = math.sqrt(1 / block_size) if i == 0 else math.sqrt(2 / block_size)
        for j in range(block_size):
            matrix[i, j] = alpha * math.cos((2 * j + 1) * i * factor)
    return matrix


DCT_MATRIX = _build_dct_matrix()
DCT_TRANSPOSE = DCT_MATRIX.T


# ---------------------------------------------------------
#  DCT / IDCT
# ---------------------------------------------------------
def _dct2(block: np.ndarray) -> np.ndarray:
    return DCT_MATRIX @ (block - 128.0) @ DCT_TRANSPOSE


def _idct2(block: np.ndarray) -> np.ndarray:
    return DCT_TRANSPOSE @ block @ DCT_MATRIX + 128.0


# ---------------------------------------------------------
#  MESSAGE → BITSTREAM
# ---------------------------------------------------------
def _message_to_bits(message: str) -> List[int]:
    message_bytes = message.encode("utf-8")
    
    if len(message_bytes) >= 2 ** 32:
        raise ValueError("Message too long!")

    length_bits = f"{len(message_bytes):032b}"
    data_bits = "".join(f"{byte:08b}" for byte in message_bytes)

    return SIGNATURE_BITS + [int(b) for b in length_bits + data_bits]


# ---------------------------------------------------------
#  ADAPTIVE COEFFICIENT + BLOCK ENERGY SELECTION
# ---------------------------------------------------------
def _ac_energy(dct_block: np.ndarray) -> float:
    """Compute AC energy of the block (exclude DC term)."""
    ac = dct_block.copy()
    ac[0, 0] = 0
    return np.sum(ac ** 2)


def _select_adaptive_coeff(dct_block: np.ndarray) -> Tuple[int, int]:
    """
    Select a coefficient adaptively based on AC magnitude ranking.
    Strategy:
    - ignore DC term
    - choose a coefficient in mid-frequency range
    - avoid extremely small or extremely large values
    """
    # Extract AC coefficients (remove DC)
    ac = np.abs(dct_block.copy())
    ac[0, 0] = 0

    # Flatten and sort indices by magnitude
    flat = ac.flatten()
    sorted_idx = np.argsort(flat)

    # Select the median-magnitude AC coefficient
    target_index = sorted_idx[len(sorted_idx) // 2]

    # Convert flat index → (i, j)
    i = target_index // BLOCK_SIZE
    j = target_index % BLOCK_SIZE

    # Safety: avoid zero-coefficients
    if abs(dct_block[i, j]) < 1:
        # fallback to (3,3)
        return (3, 3)

    return (i, j)


def _embed_bit_into_coeff(value: float, bit: int) -> float:
    coeff_int = int(round(value))

    if coeff_int == 0:
        coeff_int = 2 if bit else -2

    if (abs(coeff_int) & 1) != bit:
        if coeff_int > 0:
            coeff_int = coeff_int + 1 if bit else coeff_int - 1
        else:
            coeff_int = coeff_int - 1 if bit else coeff_int + 1

    return float(coeff_int)


# ---------------------------------------------------------
#  MAIN ADAPTIVE EMBEDDING
# ---------------------------------------------------------
def hide_message_with_dct(base_image: Image.Image, message: str) -> Image.Image:
    """
    Fully adaptive DCT-LSB encoder:
    - Picks blocks based on AC energy
    - Picks coefficient adaptively inside each block
    """
    ycbcr = base_image.convert("YCbCr")
    y, cb, cr = ycbcr.split()
    y_arr = np.array(y, dtype=np.float32)

    h, w = y_arr.shape
    pad_h = (BLOCK_SIZE - h % BLOCK_SIZE) % BLOCK_SIZE
    pad_w = (BLOCK_SIZE - w % BLOCK_SIZE) % BLOCK_SIZE
    padded = np.pad(y_arr, ((0, pad_h), (0, pad_w)), mode="edge")

    bits = _message_to_bits(message)

    # Estimate capacity based on #blocks
    total_blocks = (padded.shape[0] // BLOCK_SIZE) * (padded.shape[1] // BLOCK_SIZE)

    if len(bits) > total_blocks:
        raise ValueError("Message too large for image capacity.")

    bit_index = 0

    # Energy threshold (adaptive)
    ENERGY_THRESHOLD = 15000  # tweakable for robustness/capacity

    for row in range(0, padded.shape[0], BLOCK_SIZE):
        for col in range(0, padded.shape[1], BLOCK_SIZE):

            if bit_index >= len(bits):
                break

            block = padded[row:row + BLOCK_SIZE, col:col + BLOCK_SIZE]
            dct_block = _dct2(block)

            # --- Adaptive block selection ---
            energy = _ac_energy(dct_block)
            if energy < ENERGY_THRESHOLD:
                # Skip low-texture blocks
                continue

            # --- Adaptive coefficient selection ---
            i, j = _select_adaptive_coeff(dct_block)

            # Embed bit
            dct_block[i, j] = _embed_bit_into_coeff(dct_block[i, j], bits[bit_index])

            # Apply inverse DCT
            recon = _idct2(dct_block)
            padded[row:row + BLOCK_SIZE, col:col + BLOCK_SIZE] = np.clip(recon, 0, 255)

            bit_index += 1

        if bit_index >= len(bits):
            break

    modified = padded[:h, :w].astype(np.uint8)

    new_y = Image.fromarray(modified, mode="L")
    return Image.merge("YCbCr", (new_y, cb, cr)).convert("RGB")
