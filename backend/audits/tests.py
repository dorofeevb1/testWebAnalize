import unittest

from audits.rules import run_rules


def page(**overrides):
    result = {
        "http_status": 200,
        "page_title": "Example Domain Page",
        "has_meta_description": True,
        "has_viewport": True,
        "has_canonical": True,
    }
    result.update(overrides)
    return result


def rule_names(issues):
    return [issue["rule"] for issue in issues]


class RunRulesTests(unittest.TestCase):
    def test_healthy_page_has_no_issues(self):
        self.assertEqual(run_rules(page()), [])

    def test_http_error_is_reported(self):
        issues = run_rules(page(http_status=503))
        self.assertEqual(rule_names(issues), ["http-status"])
        self.assertEqual(issues[0]["severity"], "error")
        self.assertIn("503", issues[0]["message"])

    def test_missing_page_title(self):
        issues = run_rules(page(page_title="   "))
        self.assertEqual(rule_names(issues), ["page-title"])

    def test_short_page_title(self):
        issues = run_rules(page(page_title="Short"))
        self.assertEqual(rule_names(issues), ["page-title-length"])
        self.assertIn("too short", issues[0]["title"])

    def test_long_page_title(self):
        issues = run_rules(page(page_title="x" * 61))
        self.assertEqual(rule_names(issues), ["page-title-length"])
        self.assertIn("too long", issues[0]["title"])

    def test_missing_meta_description(self):
        issues = run_rules(page(has_meta_description=False))
        self.assertEqual(rule_names(issues), ["meta-description"])

    def test_missing_viewport(self):
        issues = run_rules(page(has_viewport=False))
        self.assertEqual(rule_names(issues), ["viewport"])

    def test_missing_canonical(self):
        issues = run_rules(page(has_canonical=False))
        self.assertEqual(rule_names(issues), ["canonical"])

    def test_several_issues_are_reported_together(self):
        issues = run_rules(
            page(
                http_status=404,
                page_title="",
                has_meta_description=False,
                has_viewport=False,
                has_canonical=False,
            )
        )
        self.assertEqual(
            rule_names(issues),
            [
                "http-status",
                "page-title",
                "meta-description",
                "viewport",
                "canonical",
            ],
        )

    def test_defaults_for_empty_result(self):
        issues = run_rules({})
        self.assertEqual(
            rule_names(issues),
            [
                "page-title",
                "meta-description",
                "viewport",
                "canonical",
            ],
        )


if __name__ == "__main__":
    unittest.main()
