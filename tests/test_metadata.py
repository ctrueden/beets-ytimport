import unittest
from beetsplug.ytimport.metadata import music_metadata, ytmusic_thumbnail, strip_full_album_prefix, strip_video_suffix

# Abridged from yt-dlp and YouTube Music (get_watch_playlist) for real videos.
ART_TRACK = {
    'id': 'PXK2dqjFSPE',
    'title': 'Terra',
    'uploader': '【公式】植松伸夫TV',
    'artists': ['Nobuo Uematsu', 'Nobuo Uematsu', 'Nobuo Uematsu'],
    'track': 'Terra',
    'album': 'FINAL FANTASY IX Original Soundtrack',
    'release_date': '20040510',
    'release_year': 2004,
    'upload_date': '20241213',
}
ART_TRACK_YTM = {
    'videoId': 'PXK2dqjFSPE',
    'title': 'Terra',
    'videoType': 'MUSIC_VIDEO_TYPE_ATV',
    'artists': [{'name': 'Nobuo Uematsu', 'id': 'UC1'}],
    'album': {'name': 'FINAL FANTASY IX Original Soundtrack', 'id': 'MPREb_1'},
    'year': '2004',
    'thumbnail': [
        {'url': 'https://lh3.googleusercontent.com/abc=w60-h60-l90-rj', 'width': 60, 'height': 60},
        {'url': 'https://lh3.googleusercontent.com/abc=w544-h544-l90-rj', 'width': 544, 'height': 544},
    ],
}
MUSIC_VIDEO = {
    'id': 'HFKaFcf2SnM',
    'title': '矢井田 瞳「Look Back Again」Music Video',
    'uploader': '矢井田瞳 Official YouTube Channel',
    'upload_date': '20250805',
}
MUSIC_VIDEO_YTM = {
    'videoId': 'HFKaFcf2SnM',
    'title': 'Look Back Again (Remastered 2004)',
    'videoType': 'MUSIC_VIDEO_TYPE_OMV',
    'artists': [{'name': 'Hitomi Yaida', 'id': 'UC2'}],
    'album': None,
    'year': None,
}
USER_UPLOAD = {
    'id': 'PNB_nnCBWHI',
    'title': 'FULL ALBUM - Fall & Rise - Brad Burr (OC ReMix)',
    'uploader': 'OverClocked ReMix: Video Game Music Community',
    'upload_date': '20260829',
}
USER_UPLOAD_YTM = {
    'videoId': 'PNB_nnCBWHI',
    'title': 'FULL ALBUM - Fall & Rise - Brad Burr (OC ReMix)',
    'videoType': 'MUSIC_VIDEO_TYPE_UGC',
    'artists': [{'name': 'OverClocked ReMix: Video Game Music Community', 'id': 'UC3'}],
}


class TestMusicMetadata(unittest.TestCase):

    def test_art_track_from_ytdlp(self):
        meta = music_metadata(ART_TRACK)
        self.assertEqual(meta['meta_artist'], 'Nobuo Uematsu')
        self.assertEqual(meta['meta_album_artist'], 'Nobuo Uematsu')
        self.assertEqual(meta['meta_title'], 'Terra')
        self.assertEqual(meta['meta_album'], 'FINAL FANTASY IX Original Soundtrack')
        self.assertEqual(meta['meta_date'], '2004-05-10')

    def test_art_track_from_ytmusic(self):
        meta = music_metadata(ART_TRACK, ART_TRACK_YTM)
        self.assertEqual(meta['meta_artist'], 'Nobuo Uematsu')
        self.assertEqual(meta['meta_title'], 'Terra')
        self.assertEqual(meta['meta_album'], 'FINAL FANTASY IX Original Soundtrack')
        self.assertEqual(meta['meta_date'], '2004-05-10')

    def test_music_video(self):
        meta = music_metadata(MUSIC_VIDEO, MUSIC_VIDEO_YTM)
        self.assertEqual(meta['meta_artist'], 'Hitomi Yaida')
        self.assertEqual(meta['meta_title'], 'Look Back Again (Remastered 2004)')
        self.assertNotIn('meta_album', meta)
        self.assertEqual(meta['meta_date'], '2025-08-05')

    def test_user_upload_keeps_title_parsing(self):
        for ytm in (None, USER_UPLOAD_YTM):
            meta = music_metadata(USER_UPLOAD, ytm)
            self.assertNotIn('meta_artist', meta)
            self.assertNotIn('meta_title', meta)
            self.assertEqual(meta['meta_date'], '2026-08-29')

    def test_removes_category_and_language(self):
        for info in (ART_TRACK, MUSIC_VIDEO, USER_UPLOAD):
            meta = music_metadata(info)
            self.assertEqual(meta['meta_genre'], '')
            self.assertEqual(meta['meta0_language'], '')

    def test_year_only(self):
        info = dict(ART_TRACK, release_date=None)
        self.assertEqual(music_metadata(info)['meta_date'], '2004')

    def test_no_date(self):
        self.assertEqual(music_metadata({'title': 'x'})['meta_date'], '')


class TestThumbnail(unittest.TestCase):

    def test_art_track(self):
        t = ytmusic_thumbnail(ART_TRACK_YTM)
        self.assertEqual(t['url'], 'https://lh3.googleusercontent.com/abc=w4000-h4000-l90-rj')
        self.assertEqual(t['ext'], 'jpg')

    def test_not_art_track(self):
        self.assertIsNone(ytmusic_thumbnail(None))
        self.assertIsNone(ytmusic_thumbnail(MUSIC_VIDEO_YTM))
        self.assertIsNone(ytmusic_thumbnail(USER_UPLOAD_YTM))


class TestFullAlbumPrefix(unittest.TestCase):

    def test_strip(self):
        for title in (
            'FULL ALBUM - Fall & Rise - Brad Burr (OC ReMix)',
            '[Full Album] Fall & Rise - Brad Burr (OC ReMix)',
            'full album: Fall & Rise - Brad Burr (OC ReMix)',
        ):
            self.assertEqual(strip_full_album_prefix(title), 'Fall & Rise - Brad Burr (OC ReMix)')

    def test_keep(self):
        for title in (
            'Men I Trust - Oncle Jazz (Full Album HQ)',
            'Full Albums I Love',
            '',
            None,
        ):
            self.assertEqual(strip_full_album_prefix(title), title)


class TestVideoSuffix(unittest.TestCase):

    def test_strip(self):
        for title in (
            'Bach: Cello Suite No. 1 in G Major, Prélude (Official Video)',
            'Bach: Cello Suite No. 1 in G Major, Prélude [Official Music Video]',
            'Bach: Cello Suite No. 1 in G Major, Prélude (Lyric Video)',
            'Bach: Cello Suite No. 1 in G Major, Prélude (official audio)',
        ):
            self.assertEqual(strip_video_suffix(title), 'Bach: Cello Suite No. 1 in G Major, Prélude')

    def test_keep(self):
        for title in (
            'Come Alive (War of the Roses)',
            'Look Back Again (Remastered 2004)',
            'Officially Missing You',
            '',
            None,
        ):
            self.assertEqual(strip_video_suffix(title), title)

    def test_ytmusic_title(self):
        ytm = dict(MUSIC_VIDEO_YTM, title='Haunted (Official Lyric Video)')
        self.assertEqual(music_metadata(MUSIC_VIDEO, ytm)['meta_title'], 'Haunted')
