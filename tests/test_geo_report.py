import unittest

from scripts.geo_report import count_inquiries, rate, read_bank, DATA, summarize_inquiries, summarize_runs


class GeoReportTest(unittest.TestCase):
    def setUp(self):
        self.bank = read_bank(DATA / "queries.csv")
        self.run = {
            "bank_version": "v1", "query_id": "en-01", "platform": "test",
            "model": "test", "search_mode": "search", "location": "test country",
            "run_at": "2026-12-26T12:00:00+00:00", "status": "valid",
            "mentioned": "yes", "shortlisted": "no", "cited": "yes",
            "accurate": "yes", "citations": "https://pioneer-metal.github.io/",
        }

    def test_failed_runs_do_not_count_as_valid(self):
        failed = {**self.run, "run_at": "2026-12-26T13:00:00+00:00", "status": "failed",
                  "mentioned": "", "shortlisted": "", "cited": "", "accurate": ""}
        counts = next(iter(summarize_runs(self.bank, [self.run, failed]).values()))
        self.assertEqual((counts["valid"], counts["failed"], counts["mentioned"]), (1, 1, 1))
        self.assertEqual(rate(counts["cited"], counts["valid"]), "100.0%")

    def test_rejects_duplicate_and_inconsistent_runs(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize_runs(self.bank, [self.run, self.run])
        with self.assertRaisesRegex(ValueError, "shortlist"):
            summarize_runs(self.bank, [{**self.run, "mentioned": "no", "shortlisted": "yes"}])
        with self.assertRaisesRegex(ValueError, "citation"):
            summarize_runs(self.bank, [{**self.run, "citations": "https://example.com/"}])

    def test_unknown_accuracy_and_empty_denominators(self):
        counts = next(iter(summarize_runs(self.bank, [{**self.run, "accurate": "unknown"}]).values()))
        self.assertEqual(counts["unassessed"], 1)
        self.assertEqual(rate(0, 0), "N/A")

    def test_inquiries_count_only_qualified_ai_and_reject_duplicates(self):
        rows = [{"reference": "a", "date": "2026-12-26", "source": "ai", "qualified": "yes"},
                {"reference": "b", "date": "2026-12-26", "source": "unknown", "qualified": "yes"}]
        self.assertEqual(count_inquiries(rows), 1)
        with self.assertRaisesRegex(ValueError, "unique"):
            count_inquiries(rows + rows[:1])

    def test_reports_separate_periods_in_utc(self):
        earlier = {**self.run, "run_at": "2027-01-01T00:30:00+02:00"}
        later = {**self.run, "run_at": "2027-01-01T12:00:00+00:00"}
        groups = summarize_runs(self.bank, [earlier, later], "month")
        self.assertEqual([key[0] for key in groups], ["2026-12-01", "2027-01-01"])
        rows = [{"reference": "a", "date": "2026-12-27", "source": "ai", "qualified": "yes"},
                {"reference": "b", "date": "2026-12-28", "source": "unknown", "qualified": "yes"}]
        inquiries = summarize_inquiries(rows, "week")
        self.assertEqual(inquiries["2026-12-21"]["qualified_ai"], 1)
        self.assertEqual(inquiries["2026-12-28"]["unknown_source"], 1)


if __name__ == "__main__":
    unittest.main()
