import unittest
from unittest.mock import patch

import main


class DetectChangesTests(unittest.TestCase):
    def test_new_available_show_triggers_notification(self):
        old_state = {"shows": {}, "dates": {}}
        new_state = {
            "shows": {
                "RAKK|123|20261217|Premium": {
                    "venue": "Rakki Cinemas: OMR, Kelambakkam",
                    "time": "07:20 PM",
                    "date": "20261217",
                    "cat": "Premium",
                    "price": "190.00",
                    "status": "3",
                }
            },
            "dates": {},
        }

        changes = main.detect_changes(old_state, new_state)

        self.assertEqual(len(changes), 1)
        self.assertIn("NEW:", changes[0])

    def test_new_sold_out_show_does_not_trigger_notification(self):
        old_state = {"shows": {}, "dates": {}}
        new_state = {
            "shows": {
                "RAKK|123|20261217|Premium": {
                    "venue": "Rakki Cinemas: OMR, Kelambakkam",
                    "time": "07:20 PM",
                    "date": "20261217",
                    "cat": "Premium",
                    "price": "190.00",
                    "status": "0",
                }
            },
            "dates": {},
        }

        self.assertEqual(main.detect_changes(old_state, new_state), [])

    def test_sold_out_show_becoming_available_triggers_notification(self):
        show = {
            "venue": "Rakki Cinemas: OMR, Kelambakkam",
            "time": "07:20 PM",
            "date": "20261217",
            "cat": "Premium",
            "price": "190.00",
            "status": "0",
        }
        old_state = {"shows": {"RAKK|123|20261217|Premium": show}, "dates": {}}
        available_show = {**show, "status": "3"}
        new_state = {
            "shows": {"RAKK|123|20261217|Premium": available_show},
            "dates": {},
        }

        changes = main.detect_changes(old_state, new_state)

        self.assertEqual(len(changes), 1)
        self.assertIn("BACK:", changes[0])

    def test_date_opening_without_available_show_does_not_notify(self):
        old_state = {"shows": {}, "dates": {"20261217": "NOT_OPEN"}}
        new_state = {"shows": {}, "dates": {"20261217": "BOOKABLE"}}

        self.assertEqual(main.detect_changes(old_state, new_state), [])

    def test_missing_email_configuration_fails(self):
        with (
            patch.object(main, "RESEND_API_KEY", ""),
            patch.object(main, "RESEND_TO_EMAIL", ""),
            patch.object(main, "RESEND_FROM_EMAIL", ""),
        ):
            with self.assertRaises(SystemExit) as error:
                main.send_email("subject", [], [], {})

        self.assertEqual(error.exception.code, 1)

    def test_main_fails_when_bms_fetch_fails(self):
        config = {
            "url": (
                "https://in.bookmyshow.com/movies/chennai/"
                "avengers-doomsday/buytickets/ET00526312"
            ),
            "dates": "20261217",
            "theatre": "Rakki",
            "time_period": "",
        }
        with (
            patch.object(main, "CONFIG", config),
            patch.object(main, "fetch_bms", return_value=None),
        ):
            with self.assertRaises(SystemExit) as error:
                main.main()

        self.assertEqual(error.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
