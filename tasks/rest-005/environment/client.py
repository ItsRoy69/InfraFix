import urllib.request

def fetch_items(base_url):
    url = base_url + "/items"
    request = urllib.request.Request(url, headers={"Authorization": "token demo"})
    with urllib.request.urlopen(request) as response:
        return response.read()
