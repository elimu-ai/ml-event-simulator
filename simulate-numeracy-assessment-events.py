from datetime import datetime, time
import json
import os
from os.path import basename
import pandas
import random
import requests

language_codes = ['ENG', 'HIN', 'TGL', 'THA', 'VIE']
print(basename(__file__), f'language_codes: {language_codes}')

# Each simulated student has a different average percentage of correct responses
students = [
    {'android_id': 'e387e38700000001', 'avg_percentage_correct': 40},
    {'android_id': 'e387e38700000002', 'avg_percentage_correct': 50},
    {'android_id': 'e387e38700000003', 'avg_percentage_correct': 60},
]
print(basename(__file__), f'students: {students}')

# Should match the package names (`applicationId`) of the Applications where
# the events originated
package_names = ['ai.elimu.launcher']
print(basename(__file__), f'package_names: {package_names}')

# Should match the `versionCode` of the Applications where the events originated
package_version = 2002004
print(basename(__file__), f'package_version: {package_version}')

# https://github.com/elimu-ai/model/blob/main/src/main/java/ai/elimu/model/v2/enums/content/NumeracySkill.java
numeracy_skill = 'ORAL_COUNTING'
numeracy_skill_ordinal = 2
print(basename(__file__), f'numeracy_skill: {numeracy_skill} ({numeracy_skill_ordinal})')

# Should be the same version as the most recent release of the Analytics app:
# https://github.com/elimu-ai/analytics/releases
analytics_version_code = 4003007
print(basename(__file__), f'analytics_version_code: {analytics_version_code}')

today = datetime.today()
date_iso_8601 = today.strftime('%Y-%m-%d')
print(basename(__file__), f'date_iso_8601: {date_iso_8601}')

# All of the day's events are generated within a 1-hour window (09:00-10:00)
window_start_ms = int(datetime.combine(today.date(), time(9, 0)).timestamp() * 1_000)
window_end_ms = window_start_ms + 1_000 * 60 * 60

# Random number of events per student per day
min_events_per_day = 0
max_events_per_day = 80

# The `ORAL_COUNTING` micro-skills are counting from 1 to x, where x is 2-20
min_count_to = 2
max_count_to = 20

# Ordinals expected by the Analytics app's CSV export. The webapp's CSV importer
# parses both columns as integers.
research_experiment_ordinal = 0
experiment_group_ordinal = 0


def simulate_numeracy_assessment_events(android_id, avg_percentage_correct):
    """
    Simulate `NumeracyAssessmentEvent`s for the `ORAL_COUNTING` skill.

    Should match the CSV format in https://github.com/elimu-ai/analytics/blob/main/app/src/main/java/ai/elimu/analytics/task/ExportEventsToCsvWorker.kt
    """
    number_of_events = random.randint(min_events_per_day, max_events_per_day)
    print(basename(__file__), f'number_of_events: {number_of_events}')

    # Spread the events randomly across the 1-hour window
    timestamps_ms = sorted(random.randrange(window_start_ms, window_end_ms) for _ in range(number_of_events))

    numeracy_assessment_events = []
    for timestamp_ms in timestamps_ms:
        # Pick one of the counting micro-skills, e.g. counting from 1 to 5
        count_to = random.randrange(min_count_to, max_count_to + 1)
        number_values = list(range(1, count_to + 1))

        # A response is either correct (1.0) or incorrect (0.0). The probability of
        # a correct response is what makes the student's average match the target.
        is_correct = random.randrange(0, 100) < avg_percentage_correct

        numeracy_assessment_events.append({
            'timestamp': timestamp_ms // 1_000,  # Seconds, like the Analytics app's CSV export
            'package_name': random.choice(package_names),
            'package_version': package_version,
            'mastery_score': 1.0 if is_correct else 0.0,
            'time_spent_ms': random.randrange(1_000 * 2, 1_000 * 20),
            'additional_data': json.dumps({'number_values': number_values}, separators=(',', ':')),
            'research_experiment': research_experiment_ordinal,
            'experiment_group': experiment_group_ordinal,
            'numeracy_skill': numeracy_skill_ordinal,
        })
    return numeracy_assessment_events


def main():
    for language_code in language_codes:
        print()
        print(basename(__file__), f'language_code: {language_code}')

        base_url = f'http://{language_code.lower()}.elimu.ai'
        # base_url = 'http://localhost:8080/webapp'
        print(basename(__file__), f'base_url: {base_url}')

        rest_url = f'{base_url}/rest/v2'
        print(basename(__file__), f'rest_url: {rest_url}')

        for student in students:
            android_id = student['android_id']
            avg_percentage_correct = student['avg_percentage_correct']
            print()
            print(basename(__file__), f'android_id: {android_id}')
            print(basename(__file__), f'avg_percentage_correct: {avg_percentage_correct}%')

            numeracy_assessment_events = simulate_numeracy_assessment_events(android_id, avg_percentage_correct)
            if len(numeracy_assessment_events) == 0:
                print(basename(__file__), 'Zero events. Skipping CSV export and upload.')
                continue
            numeracy_assessment_events_df = pandas.DataFrame(numeracy_assessment_events)

            # Export to CSV
            language_dir = f'lang-{language_code}'
            android_id_dir = os.path.join(language_dir, f'android-id-{android_id}')
            version_code_dir = os.path.join(android_id_dir, f'version-code-{analytics_version_code}')
            numeracy_assessment_events_dir = os.path.join(version_code_dir, 'numeracy-assessment-events')
            os.makedirs(numeracy_assessment_events_dir, exist_ok=True)
            csv_path = os.path.join(numeracy_assessment_events_dir, f'{android_id}_{analytics_version_code}_numeracy-assessment-events_{date_iso_8601}.csv')
            print(basename(__file__), f'csv_path: {csv_path}')
            numeracy_assessment_events_df.to_csv(csv_path, index=False)

            # Upload to webapp's REST API
            endpoint_url = f'{rest_url}/analytics/numeracy-assessment-events/csv'
            print(basename(__file__), f'endpoint_url: {endpoint_url}')
            with open(csv_path, 'r') as file:
                files = {'file': file}
                response = requests.post(endpoint_url, files=files)
                print(basename(__file__), f'response: {response}')
                if response.status_code != requests.codes.ok:
                    raise requests.HTTPError(
                        f'CSV upload to {endpoint_url} returned HTTP {response.status_code}, expected 200 OK',
                        response=response,
                    )


if __name__ == '__main__':
    main()
