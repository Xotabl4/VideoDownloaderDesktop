"""Тесты VkPlaylist: разбор ссылки, кодировка, payload."""

from video_downloader.core import vk_playlist


def test_matches_playlist():
    assert vk_playlist.matches("https://vk.com/video/playlist/-174476437_2")
    assert vk_playlist.matches("https://vkvideo.ru/playlist/-1_5")
    assert not vk_playlist.matches("https://vk.com/video-1_456")


def test_parse_ref():
    ref = vk_playlist.parse("https://vk.com/video/playlist/-174476437_2")
    assert ref.owner_id == "-174476437"
    assert ref.section_id == "2"


def test_decode_utf8():
    assert vk_playlist.decode("привет".encode("utf-8")) == "привет"


def test_decode_cp1251():
    assert vk_playlist.decode("Привет".encode("cp1251")) == "Привет"


def test_payload_blocked_and_login():
    assert isinstance(vk_playlist.parse_payload('{"payload":["4"]}', "2"), vk_playlist.Blocked)
    assert isinstance(vk_playlist.parse_payload('{"payload":["3"]}', "2"), vk_playlist.LoginRequired)


def test_payload_ok():
    body = '{"payload":["0",[{"playlist_2":{"total":7,"list":[["", "<a class=\'VideoCard__owner\'>Иван</a>"]]}}]]}'
    info = vk_playlist.parse_payload(body, "2")
    assert isinstance(info, vk_playlist.Ok)
    assert info.total == 7
    assert info.owner == "Иван"


def test_payload_unknown():
    assert isinstance(vk_playlist.parse_payload("not json", "2"), vk_playlist.Unknown)


def test_unescape_html():
    assert vk_playlist.unescape_html("&quot;x&quot; &amp; y") == '"x" & y'
