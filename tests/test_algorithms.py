import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.algorithms.hybrid import (
    comprimir_hibrido,
    comprimir_huffman,
    descomprimir_hibrido,
    descomprimir_huffman,
)
from src.algorithms.lz77 import comprimir_lz77, descomprimir_lz77

ALGORITMOS = [
    (comprimir_huffman, descomprimir_huffman),
    (comprimir_lz77, descomprimir_lz77),
    (comprimir_hibrido, descomprimir_hibrido),
]


@pytest.mark.parametrize("comprimir,descomprimir", ALGORITMOS)
@pytest.mark.parametrize(
    "datos",
    [
        b"",
        b"x",
        b"x" * 12000,
        bytes(range(256)),
        b"abc" * 12000,
        "¡Cusco, Perú!".encode(),
    ],
)
def test_casos(comprimir, descomprimir, datos):
    assert descomprimir(comprimir(datos)) == datos


@pytest.mark.parametrize("comprimir,descomprimir", ALGORITMOS)
@settings(max_examples=50, deadline=None)
@given(datos=st.binary(max_size=4096))
def test_binarios(comprimir, descomprimir, datos):
    assert descomprimir(comprimir(datos)) == datos
