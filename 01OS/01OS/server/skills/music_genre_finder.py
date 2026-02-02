import json
import urllib.request
import urllib.parse


def music_genre_finder(artist=None, track=None) -> str:
    """
    Finds the music genre(s) for a given artist or track using the MusicBrainz API.

    Parameters:
        artist (str): The artist name to look up genres for.
        track (str): The track/song title to look up genres for (works best when artist is also provided).

    Returns:
        A string describing the genre(s) found.

    Examples:
        music_genre_finder(artist="Radiohead")
        music_genre_finder(artist="Miles Davis", track="So What")
        music_genre_finder(track="Bohemian Rhapsody")
    """
    if not artist and not track:
        raise ValueError("At least one of 'artist' or 'track' must be provided.")

    base_url = "https://musicbrainz.org/ws/2"
    headers = {
        "User-Agent": "01OS-MusicGenreFinder/1.0 (https://github.com/OpenInterpreter/01)",
        "Accept": "application/json",
    }

    genres = []

    if artist and not track:
        # Search for artist and retrieve their tags/genres
        query = urllib.parse.quote(artist)
        url = f"{base_url}/artist/?query=artist:{query}&fmt=json&limit=1"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        artists = data.get("artists", [])
        if not artists:
            return f"No artist found matching '{artist}'."

        matched = artists[0]
        artist_name = matched.get("name", artist)
        tags = matched.get("tags", [])
        genres = sorted(tags, key=lambda t: t.get("count", 0), reverse=True)
        genre_names = [t["name"] for t in genres[:10]]

        if not genre_names:
            return f"No genre information found for artist '{artist_name}'."

        return f"Genres for {artist_name}: {', '.join(genre_names)}"

    if track:
        # Search for recording to find genre tags
        if artist:
            query = urllib.parse.quote(f'recording:"{track}" AND artist:"{artist}"')
        else:
            query = urllib.parse.quote(f'recording:"{track}"')

        url = f"{base_url}/recording/?query={query}&fmt=json&limit=1"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        recordings = data.get("recordings", [])
        if not recordings:
            return f"No recording found matching track '{track}'" + (
                f" by '{artist}'." if artist else "."
            )

        recording = recordings[0]
        title = recording.get("title", track)
        rec_artists = recording.get("artist-credit", [])
        artist_name = rec_artists[0]["name"] if rec_artists else "Unknown Artist"
        tags = recording.get("tags", [])
        genres = sorted(tags, key=lambda t: t.get("count", 0), reverse=True)
        genre_names = [t["name"] for t in genres[:10]]

        if genre_names:
            return f"Genres for '{title}' by {artist_name}: {', '.join(genre_names)}"

        # Fall back to artist lookup if recording has no tags
        if rec_artists:
            artist_id = rec_artists[0].get("artist", {}).get("id")
            if artist_id:
                url = f"{base_url}/artist/{artist_id}?inc=tags&fmt=json"
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode())

                tags = data.get("tags", [])
                genres = sorted(
                    tags, key=lambda t: t.get("count", 0), reverse=True
                )
                genre_names = [t["name"] for t in genres[:10]]

                if genre_names:
                    return (
                        f"No genre tags on the track itself, but genres for "
                        f"artist {artist_name}: {', '.join(genre_names)}"
                    )

        return (
            f"No genre information found for '{title}' by {artist_name}."
        )
