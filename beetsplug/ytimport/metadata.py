'''Music metadata for downloaded videos, from yt-dlp and YouTube Music.'''
import re
import yt_dlp

# YouTube Music video types whose artist and title are the music's own:
# art tracks (audio from a "Topic" or artist channel), official music videos,
# and other official uploads. User uploads (MUSIC_VIDEO_TYPE_UGC) are not.
OFFICIAL_VIDEO_TYPES = (
    'MUSIC_VIDEO_TYPE_ATV',
    'MUSIC_VIDEO_TYPE_OMV',
    'MUSIC_VIDEO_TYPE_OFFICIAL_SOURCE_MUSIC',
)

full_album_prefix_regex = re.compile(r'^\s*[\[(]?full album\b[\])]?\s*[-–|:]?\s*', re.IGNORECASE)
# Note: "(Official Video)", "[Official Audio]", "(Lyric Video)" and the like.
video_suffix_regex = re.compile(r'\s*[\[(](official\b[^)\]]*|(lyric|music) video|audio)[)\]]', re.IGNORECASE)
thumbnail_size_regex = re.compile(r'=w\d+-h\d+[^/]*$')


def ytmusic_track(video_id):
    '''Returns YouTube Music's info on the given video, or None.'''
    import ytmusicapi
    tracks = ytmusicapi.YTMusic().get_watch_playlist(video_id, limit=1).get('tracks') or []
    return tracks[0] if tracks and tracks[0].get('videoId') == video_id else None


def music_metadata(info, ytm=None):
    '''
    Returns yt-dlp metadata overrides (meta_* fields) for a video.

    info: the video's yt-dlp info dict.
    ytm: YouTube Music's info on the video (see ytmusic_track), if any.
    '''
    meta = {
        # Note: YouTube's category ("Music") is not a genre, and the audio
        # track's language is often wrong (e.g. "eng" for Japanese songs).
        'meta_genre': '',
        'meta0_language': '',
    }
    date = _iso_date(info.get('release_date')) or str(info.get('release_year') or '')
    if ytm and ytm.get('videoType') in OFFICIAL_VIDEO_TYPES:
        artists = _unique(a.get('name') for a in ytm.get('artists') or [])
        title = strip_video_suffix(ytm.get('title'))
        album = (ytm.get('album') or {}).get('name') or info.get('album')
        date = date or str(ytm.get('year') or '')
    else:
        # Note: yt-dlp gets these from the description of art tracks, which
        # repeats an artist once per role ("Terra · Nobuo Uematsu · Nobuo Uematsu").
        artists = _unique(info.get('artists') or [])
        title = info.get('track')
        album = info.get('album')
    if artists and title:
        artist = ', '.join(artists)
        meta.update(meta_artist=artist, meta_album_artist=artist, meta_title=title)
        if album:
            meta['meta_album'] = album
    meta['meta_date'] = date or _iso_date(info.get('upload_date'))
    return meta


def ytmusic_thumbnail(ytm):
    '''
    Returns the album art of an art track as a yt-dlp thumbnail, or None.

    Art tracks' video thumbnails are the square album art, scaled down and
    padded to 16:9. YouTube Music serves it square, up to its full size.
    '''
    if not ytm or ytm.get('videoType') != 'MUSIC_VIDEO_TYPE_ATV':
        return None
    thumbnails = ytm.get('thumbnail') or []
    url = thumbnails[-1].get('url') if thumbnails else None
    if not url or not thumbnail_size_regex.search(url):
        return None
    return {
        'id': 'ytmusic',
        'url': thumbnail_size_regex.sub('=w4000-h4000-l90-rj', url),
        'ext': 'jpg',
    }


def strip_video_suffix(title):
    '''Strips "(Official Video)" and the like from a title.'''
    return video_suffix_regex.sub('', title).strip() if title else title


def strip_full_album_prefix(title):
    '''Strips a leading "FULL ALBUM - " from a video title.'''
    return full_album_prefix_regex.sub('', title) if title else title


class MusicMetadataPP(yt_dlp.postprocessor.PostProcessor):
    '''Sets music metadata, from YouTube Music when it knows the video.'''

    def __init__(self, ytmusic=True):
        super(MusicMetadataPP, self).__init__()
        self.ytmusic = ytmusic

    def run(self, info):
        ytm = None
        if self.ytmusic and info.get('extractor_key') == 'Youtube':
            try:
                ytm = ytmusic_track(info['id'])
            except Exception as e:
                self.report_warning('YouTube Music lookup failed: {}'.format(e))
        if ytm:
            self.to_screen('YouTube Music: {} by {} ({})'.format(
                ytm.get('title'),
                ', '.join(a.get('name', '') for a in ytm.get('artists') or []),
                ytm.get('videoType')))
        meta = music_metadata(info, ytm)
        info.update(meta)
        if 'meta_title' not in meta:
            info['title'] = strip_video_suffix(strip_full_album_prefix(info.get('title')))
        thumbnail = ytmusic_thumbnail(ytm)
        if thumbnail:
            info['thumbnails'] = (info.get('thumbnails') or []) + [thumbnail]
        return [], info


def _iso_date(yyyymmdd):
    '''Formats a yt-dlp date (YYYYMMDD) as YYYY-MM-DD, which beets parses.'''
    s = str(yyyymmdd or '')
    return '{}-{}-{}'.format(s[0:4], s[4:6], s[6:8]) if re.fullmatch(r'\d{8}', s) else ''


def _unique(values):
    '''Returns the non-empty values, without duplicates, in order.'''
    return list(dict.fromkeys(v for v in values if v))
