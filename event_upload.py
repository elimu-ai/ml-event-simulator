import requests


def upload_csv(endpoint_url, csv_path):
    """Require HTTP 200 OK for the CSV upload so failed uploads fail the workflow."""
    with open(csv_path, 'rb') as file:
        response = requests.post(endpoint_url, files={'file': file})

    if response.status_code != 200:
        raise requests.HTTPError(
            f'CSV upload to {endpoint_url} returned HTTP {response.status_code} (expected 200 OK)',
            response=response,
        )

    # A redirect can turn the POST into a GET that succeeds without uploading the file.
    if response.history and response.request.method != 'POST':
        raise requests.HTTPError(f'CSV upload to {endpoint_url} was redirected to a GET', response=response)

    return response
