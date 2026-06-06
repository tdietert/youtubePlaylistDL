#!/usr/bin/env python3
"""
Basic test script for ytPlaylistDL.py
Tests core functionality without downloading actual videos.
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Add the current directory to the path to import ytPlaylistDL
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Mock sys.argv to prevent the main script from running during import
sys.argv = ['ytPlaylistDL.py']

try:
    import ytPlaylistDL
except SystemExit:
    # Expected - the script tries to run when imported
    pass


class TestYouTubePlaylistDL(unittest.TestCase):
    """Test cases for YouTube Playlist Downloader functions."""

    def test_get_human_time(self):
        """Test time formatting function."""
        # Test seconds
        self.assertEqual(ytPlaylistDL.getHumanTime(30), "30 second(s)")
        
        # Test minutes
        self.assertEqual(ytPlaylistDL.getHumanTime(90), "1 minute(s)")
        self.assertEqual(ytPlaylistDL.getHumanTime(150), "2 minute(s)")
        
        # Test hours
        self.assertEqual(ytPlaylistDL.getHumanTime(3600), "1 hour(s)")
        self.assertEqual(ytPlaylistDL.getHumanTime(7200), "2 hour(s)")

    def test_bytes_to_str(self):
        """Test bytes to string conversion function."""
        # Test bytes
        self.assertEqual(ytPlaylistDL.bytestostr(512), "512.00b")
        
        # Test kilobytes
        self.assertEqual(ytPlaylistDL.bytestostr(1024), "1.00Kb")
        self.assertEqual(ytPlaylistDL.bytestostr(1536), "1.50Kb")
        
        # Test megabytes
        self.assertEqual(ytPlaylistDL.bytestostr(1024*1024), "1.00Mb")
        
        # Test gigabytes
        self.assertEqual(ytPlaylistDL.bytestostr(1024*1024*1024), "1.00Gb")

    def test_get_playlist_url_id(self):
        """Test playlist URL ID extraction."""
        # Test valid playlist URL
        url1 = "https://www.youtube.com/playlist?list=PLVJcUspOFG-Np-YotXlPviRUK_MKyvwId"
        expected_id = "PLVJcUspOFG-Np-YotXlPviRUK_MKyvwId"
        self.assertEqual(ytPlaylistDL.getPlaylistUrlID(url1), expected_id)
        
        # Test URL with additional parameters
        url2 = "https://www.youtube.com/playlist?list=PLVJcUspOFG-Np-YotXlPviRUK_MKyvwId&index=1"
        self.assertEqual(ytPlaylistDL.getPlaylistUrlID(url2), expected_id)

    def test_get_playlist_url_id_invalid(self):
        """Test playlist URL ID extraction with invalid URL."""
        with self.assertRaises(SystemExit):
            ytPlaylistDL.getPlaylistUrlID("https://www.youtube.com/watch?v=invalid")

    def test_get_final_video_url(self):
        """Test final video URL construction."""
        vid_urls = ["watch?v=abc123&list=playlist123", "watch?v=def456&list=playlist123&index=2"]
        expected = [
            "http://www.youtube.com/watch?v=abc123",
            "http://www.youtube.com/watch?v=def456"
        ]
        result = ytPlaylistDL.getFinalVideoUrl(vid_urls)
        self.assertEqual(result, expected)

    @patch('ytPlaylistDL.urllib.request.urlopen')
    def test_get_page_html_success(self, mock_urlopen):
        """Test successful HTML page retrieval."""
        # Mock the response
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html>test content</html>"
        mock_urlopen.return_value = mock_response
        
        result = ytPlaylistDL.getPageHtml("https://example.com")
        self.assertIn("test content", result)

    def test_progress_bar_initialization(self):
        """Test progress bar class initialization."""
        bar = ytPlaylistDL.progressBar()
        self.assertEqual(bar.barlength, 25)
        self.assertEqual(bar.position, 0)
        self.assertEqual(bar.longest, 0)
        
        # Test custom bar length
        custom_bar = ytPlaylistDL.progressBar(barlength=50)
        self.assertEqual(custom_bar.barlength, 50)


if __name__ == '__main__':
    print("Running basic tests for ytPlaylistDL...")
    unittest.main(verbosity=2)