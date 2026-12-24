"""Тесты RuTubeQuality: разбор ссылки, мастер-плейлист, выбор варианта."""

from video_downloader.core import rutube_quality

_MASTER = """#EXTM3U
#EXT-X-STREAM-INF:BANDWIDTH=5000000,RESOLUTION=1920x1080,CODECS="avc1.640028,mp4a.40.2",FRAME-RATE=30
https://cdn/1080.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=12000000,RESOLUTION=3840x1920,CODECS="avc1.640033,mp4a.40.2",FRAME-RATE=25
https://cdn/4k.m3u8
"""


def test_matches_and_id():
    url = "https://rutube.ru/video/abcdef0123456789abcdef0123456789/"
    assert rutube_quality.matches(url)
    assert rutube_quality.video_id(url) == "abcdef0123456789abcdef0123456789"
    assert not rutube_quality.matches("https://rutube.ru/plst/525046/")


def test_parse_master():
    variants = rutube_quality.parse_master(_MASTER, "https://cdn/")
    assert len(variants) == 2
    assert variants[0].width == 3840  # сортировка по убыванию ширины
    assert variants[1].width == 1920
    assert variants[0].codecs.startswith("avc1")
    assert variants[0].url == "https://cdn/4k.m3u8"


def test_pick_variant():
    v = [
        rutube_quality.Variant(1080, 1080, 1, "avc1", 30.0, "a"),
        rutube_quality.Variant(720, 720, 1, "avc1", 30.0, "b"),
        rutube_quality.Variant(480, 480, 1, "avc1", 30.0, "c"),
    ]
    assert rutube_quality.pick_variant(v, 720).url == "b"
    assert rutube_quality.pick_variant(v, 500).url == "c"  # ближайшая меньшая
    assert rutube_quality.pick_variant(v, 2000).url == "a"  # ближайшая меньшая сверху
