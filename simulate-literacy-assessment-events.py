from datetime import datetime, time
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
package_names = ['ai.elimu.soundcards', 'ai.elimu.visemes']
print(basename(__file__), f'package_names: {package_names}')

# https://github.com/elimu-ai/model/blob/main/src/main/java/ai/elimu/model/v2/enums/content/LiteracySkill.java
literacy_skill = 'PHONEMIC_AWARENESS'
literacy_skill_ordinal = 3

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


def simulate_literacy_assessment_events(android_id, avg_percentage_correct, sounds_df: pandas.DataFrame):
    """
    Simulate `LiteracyAssessmentEvent`s for the `PHONEMIC_AWARENESS` skill.

    Should match the CSV format in https://github.com/elimu-ai/analytics/blob/main/app/src/main/java/ai/elimu/analytics/task/ExportEventsToCsvWorker.kt
    """
    number_of_events = random.randint(min_events_per_day, max_events_per_day)
    print(basename(__file__), f'number_of_events: {number_of_events}')

    # Spread the events randomly across the 1-hour window
    timestamps_ms = sorted(random.randrange(window_start_ms, window_end_ms) for _ in range(number_of_events))

    literacy_assessment_events = []
    for index, timestamp_ms in enumerate(timestamps_ms):
        random_sound = sounds_df.loc[random.randrange(0, len(sounds_df.index))]

        # A response is either correct (1.0) or incorrect (0.0). The probability of
        # a correct response is what makes the student's average match the target.
        is_correct = random.randrange(0, 100) < avg_percentage_correct

        literacy_assessment_events.append({
            'id': index,
            'timestamp': timestamp_ms // 1_000,  # Seconds, like the Analytics app's CSV export
            'package_name': random.choice(package_names),
            'mastery_score': 1.0 if is_correct else 0.0,
            'time_spent_ms': random.randrange(1_000 * 2, 1_000 * 20),
            'additional_data': f'{{"sound_id":{random_sound.id}}}',
            'research_experiment': None,
            'experiment_group': None,
            'literacy_skill': literacy_skill_ordinal
        })
    return literacy_assessment_events


for language_code in language_codes:
    print()
    print(basename(__file__), f'language_code: {language_code}')

    sounds_csv_url = f'https://raw.githubusercontent.com/elimu-ai/webapp-lfs/refs/heads/main/lang-{language_code}/sounds.csv'
    print(basename(__file__), f'sounds_csv_url: {sounds_csv_url}')
    sounds_df = pandas.read_csv(sounds_csv_url)
    number_of_sounds = len(sounds_df.index)
    print(basename(__file__), f'number_of_sounds: {number_of_sounds}')
    if (number_of_sounds == 0):
        print(basename(__file__), 'Zero sounds. Skipping event simulation.')
        continue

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

        literacy_assessment_events = simulate_literacy_assessment_events(android_id, avg_percentage_correct, sounds_df)
        if (len(literacy_assessment_events) == 0):
            print(basename(__file__), 'Zero events. Skipping CSV export and upload.')
            continue
        literacy_assessment_events_df = pandas.DataFrame(literacy_assessment_events)

        # Export to CSV
        language_dir = f'lang-{language_code}'
        android_id_dir = os.path.join(language_dir, f'android-id-{android_id}')
        version_code_dir = os.path.join(android_id_dir, f'version-code-{analytics_version_code}')
        literacy_assessment_events_dir = os.path.join(version_code_dir, 'literacy-assessment-events')
        if not os.path.exists(literacy_assessment_events_dir):
            os.makedirs(literacy_assessment_events_dir)
        csv_path = os.path.join(literacy_assessment_events_dir, f'{android_id}_{analytics_version_code}_literacy-assessment-events_{date_iso_8601}.csv')
        print(basename(__file__), f'csv_path: {csv_path}')
        literacy_assessment_events_df.to_csv(csv_path, index=False)

        # Upload to webapp's REST API
        endpoint_url = f'{rest_url}/analytics/literacy-assessment-events/csv'
        print(basename(__file__), f'endpoint_url: {endpoint_url}')
        with open(csv_path, 'r') as file:
            files = {'file': file}
            response = requests.post(endpoint_url, files=files, allow_redirects=False)
            print(basename(__file__), f'response: {response}')
            if response.status_code != requests.codes.ok:
                raise requests.HTTPError(
                    f'CSV upload to {endpoint_url} returned HTTP {response.status_code}, expected 200 OK',
                    response=response,
                )
