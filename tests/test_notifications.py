import unittest
from unittest.mock import MagicMock, Mock, patch

import main


class DetectChangesTests(unittest.TestCase):
    def test_emergency_subject_is_red_label_ready_with_siren_symbols(self):
        subject = main.emergency_subject("Avengers: Doomsday", 3)

        self.assertEqual(
            subject,
            "🚨 DOOMS Day Emergency 🚨: Avengers: Doomsday - 3 change(s)",
        )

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

    def test_theatre_filter_excludes_other_locations(self):
        rakki_show = Mock(
            venue_name="Rakki Cinemas: OMR, Kelambakkam",
            date_code="20261217",
            time_code="",
        )
        other_show = Mock(
            venue_name="PVR Cinemas: Chennai",
            date_code="20261217",
            time_code="",
        )

        filtered = main.filter_shows(
            [rakki_show, other_show],
            "Rakki Cinemas: OMR, Kelambakkam",
            "",
            "",
        )

        self.assertEqual(filtered, [rakki_show])

    def test_missing_email_configuration_fails(self):
        with (
            patch.object(main, "GMAIL_ADDRESS", ""),
            patch.object(main, "GMAIL_APP_PASSWORD", ""),
        ):
            with self.assertRaises(SystemExit) as error:
                main.send_email("subject", [], [], {})

        self.assertEqual(error.exception.code, 1)

    def test_gmail_email_is_sent_with_configured_credentials(self):
        server = MagicMock()
        with (
            patch.object(main, "GMAIL_ADDRESS", "alerts@gmail.com"),
            patch.object(main, "GMAIL_APP_PASSWORD", "abcd efgh ijkl mnop"),
            patch.object(
                main, "GMAIL_CC", "first@example.com, second@example.com"
            ),
            patch.object(main.smtplib, "SMTP") as smtp,
        ):
            smtp.return_value.__enter__.return_value = server
            main.send_email("🚨 DOOMS Day Emergency 🚨", [], [], {"name": "Test"})

        smtp.assert_called_once_with("smtp.gmail.com", 587, timeout=20)
        server.starttls.assert_called_once()
        server.login.assert_called_once_with("alerts@gmail.com", "abcdefghijklmnop")
        sent_message = server.send_message.call_args.args[0]
        self.assertEqual(sent_message["To"], "alerts@gmail.com")
        self.assertEqual(
            sent_message["Cc"], "first@example.com, second@example.com"
        )
        self.assertEqual(
            server.send_message.call_args.kwargs["to_addrs"],
            [
                "alerts@gmail.com",
                "first@example.com",
                "second@example.com",
            ],
        )
        self.assertIn("DOOMS Day Emergency", sent_message["Subject"])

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

    def test_main_requires_bms_url(self):
        with (
            patch.object(main, "CONFIG", {"url": ""}),
            self.assertRaises(SystemExit) as error,
        ):
            main.main()

        self.assertEqual(error.exception.code, 1)


class DynamicDateFetchTests(unittest.TestCase):
    def test_fetches_today_and_all_bms_dates_without_fallback_duplicates(self):
        initial_data = {"initial": True}
        date_18_data = {"date": "20261218"}
        date_19_data = {"date": "20261219"}
        initial_show = Mock(date_code="20261217")
        date_18_show = Mock(date_code="20261218")
        date_19_show = Mock(date_code="20261219")
        date_20_data = {"date": "20261220"}
        fallback_show = Mock(date_code="20261217")
        dates = [
            main.DateInfo("20261217", "BOOKABLE"),
            main.DateInfo("20261218", "AVAILABLE"),
            main.DateInfo("20261219", "AVAILABLE"),
            main.DateInfo("20261220", "NOT_OPEN"),
        ]

        with (
            patch.object(
                main,
                "fetch_bms",
                side_effect=[
                    initial_data,
                    {"date": "20261201"},
                    date_18_data,
                    date_19_data,
                    date_20_data,
                ],
            ) as fetch,
            patch.object(main, "parse_dates", return_value=dates),
            patch.object(
                main,
                "parse_shows",
                side_effect=[
                    [initial_show],
                    [fallback_show],
                    [date_18_show],
                    [date_19_show],
                    [],
                ],
            ),
        ):
            data, fetched_dates, shows, failed_dates = (
                main.fetch_dynamic_schedule(
                    "ET00526312", "CHEN", "chennai", "13.056", "80.206", "tf3",
                    "20261201",
                )
            )

        self.assertIs(data, initial_data)
        self.assertEqual(fetched_dates, dates)
        self.assertEqual(shows, [initial_show, date_18_show, date_19_show])
        self.assertEqual(failed_dates, [])
        self.assertEqual(
            [call.args[1] for call in fetch.call_args_list],
            ["", "20261201", "20261218", "20261219", "20261220"],
        )


if __name__ == "__main__":
    unittest.main()
