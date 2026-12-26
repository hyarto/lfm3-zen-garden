import json
import tempfile
import unittest

from helpers import make_engine

import cluster
import fakes


class MetricsTests(unittest.TestCase):
    def test_reads_common_shapes_and_ignores_the_rest(self):
        got = cluster.read_metrics({"nodes": [{"name": "a", "gpu_temp": 81, "cpu_percent": 90, "ram_gb": 64},
                                              {"name": "b", "temp_c": 45, "gpu_util": 0.5}], "total_images": 1200})
        self.assertEqual(got, {"temp": 81.0, "load": 0.7, "images": 1200})
        self.assertEqual(cluster.read_metrics({"hello": "x"}), {"temp": None, "load": None, "images": None})

    def test_moods(self):
        self.assertEqual(cluster.mood_of({"temp": 85}, "night"), "humid")
        self.assertEqual(cluster.mood_of({"load": 0.9}, "morning"), "thunder")
        self.assertEqual(cluster.mood_of({"load": 0.05}, "night"), "quiet")
        self.assertEqual(cluster.mood_of({"load": 0.05}, "morning"), "calm")
        self.assertEqual(cluster.mood_of({}, "night"), "calm")


class BarometerTests(unittest.TestCase):
    def setUp(self):
        self.data = {"nodes": [{"cpu_percent": 95}], "total_images": 999}
        routes = {
            "/api/cluster": lambda b: (200, "application/json", json.dumps(self.data).encode()),
            "/api/feed/manifest": lambda b: (200, "application/json",
                                             json.dumps({"items": [{"seq": 7, "webp_url": "/a.webp"}]}).encode()),
            "/a.webp": lambda b: (200, "image/png", fakes.png_bytes()),
        }
        self.url, server, _ = fakes.serve(routes)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

    def test_off_by_default_then_weather_and_one_postcard_per_milestone(self):
        eng = make_engine()
        baro = eng.barometer = cluster.Barometer(eng.db, tempfile.mkdtemp(), self.url + "/api/cluster", self.url)
        baro.maybe_poll(force=True)
        self.assertEqual(baro.metrics, {})
        eng.set_cluster_sync(True)
        baro.wait()
        self.assertEqual(eng._apply_cluster(1, "morning", "clear"), "rain")
        self.assertEqual(eng._apply_cluster(2, "morning", "clear"), "clear")  # no nagging while unchanged
        cards = lambda: [i for i in eng.db.list_items() if i["origin"] == "feed16_photo"]
        self.assertEqual(cards(), [])  # first reading only sets the mark
        self.data["total_images"] = 1000
        baro.poll()
        baro.poll()
        self.assertEqual(len(cards()), 1)

    def test_unreachable_cluster_is_only_reported(self):
        eng = make_engine()
        eng.barometer = cluster.Barometer(eng.db, "/tmp", "http://127.0.0.1:1/api/cluster")
        eng.set_cluster_sync(True)
        eng.barometer.wait()
        eng.step_once()
        self.assertIn("unreachable", eng.get_snapshot()["cluster"]["error"])


if __name__ == "__main__":
    unittest.main()

    def test_real_box16_cluster_schema(self):
        sample = {
            "cluster": {
                "online_nodes": 4,
                "cur_avg_cpu": 25.7,
                "cur_avg_npu": 44.9,
                "win_avg_temp_npu": 58.7,
                "hottest_temp_c": 94.6,
                "ram_pct": 64.1,
                "disk_pct": 40.8,
                "gpu22": {"feed_consumer": {"session_generated": 16528}},
            },
            "nodes": [],
        }
        m = cluster.read_metrics(sample)
        self.assertEqual(m, {"temp": 58.7, "load": 0.449, "images": 16528})
