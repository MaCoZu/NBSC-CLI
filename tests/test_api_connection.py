#!/usr/bin/env python
"""
Quick test to check NBSC API connectivity
"""

import requests


def test_api():
    """Test the NBSC API connection"""

    url = "https://data.stats.gov.cn/easyquery.htm"

    params = {
        "m": "getTree",
        "dbcode": "hgyd",
        "wdcode": "zb",
        "id": "zb",
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
        "Accept": "application/json, */*; q=0.01",
        "Referer": "https://data.stats.gov.cn/easyquery.htm",
    }

    print("🔍 Testing NBSC API Connection...\n")
    print(f"URL: {url}")
    print(f"Params: {params}\n")

    try:
        response = requests.get(url, params=params, headers=headers, timeout=30)

        print(f"✓ Status Code: {response.status_code}")
        print(f"✓ Content-Type: {response.headers.get('Content-Type')}")
        print(f"✓ Response Length: {len(response.text)} bytes\n")

        # Show first 500 chars of response
        print("Response Preview:")
        print("-" * 70)
        print(response.text[:500])
        print("-" * 70)

        # Try to parse as JSON
        try:
            data = response.json()
            print("\n✓ JSON parsed successfully!")
            print(f"✓ Response type: {type(data)}")
            if isinstance(data, list):
                print(f"✓ Number of items: {len(data)}")
                if data:
                    print(f"✓ First item keys: {list(data[0].keys())}")
        except Exception as e:
            print(f"\n✗ JSON parsing failed: {e}")
            print("\n⚠️  The API is not returning valid JSON!")
            print("This could mean:")
            print("  1. The API has changed or is down")
            print("  2. Requests are being blocked")
            print("  3. Network/firewall issues")

    except requests.exceptions.ConnectionError as e:
        print(f"✗ Connection failed: {e}")
    except requests.exceptions.Timeout:
        print("✗ Request timed out after 30 seconds")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")


if __name__ == "__main__":
    test_api()
