from .grid import make_mock_grid


def generate_hair_grid(prompt: str) -> bytes:
    return make_mock_grid(5, 4, 'HAIR')


def generate_color_grid(prompt: str) -> bytes:
    return make_mock_grid(4, 3, 'COLOR')
