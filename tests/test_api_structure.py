"""
Test script to see the API response structure including wdnotes
"""

import json

import requests


def test_get_tree():
    """Test getTree API call to see wdnotes structure"""
    url = "https://data.stats.gov.cn/english/easyquery.htm"

    # Test with a known node
    params = {
        "m": "getTree",
        "dbcode": "hgyd",  # Monthly data
        "wdcode": "zb",
        "id": "zb",
    }

    response = requests.get(url, params=params, timeout=10)
    response.encoding = "utf-8"

    nodes = response.json()

    print("=" * 80)
    print("RESPONSE STRUCTURE")
    print("=" * 80)
    print(f"\nType: {type(nodes)}")
    print(f"Number of nodes: {len(nodes)}")

    if nodes:
        print("\n" + "=" * 80)
        print("FIRST NODE (full structure):")
        print("=" * 80)
        print(json.dumps(nodes[0], indent=2, ensure_ascii=False))

        print("\n" + "=" * 80)
        print("ALL NODE KEYS:")
        print("=" * 80)
        for i, node in enumerate(nodes[:5], 1):
            print(f"\nNode {i}: {node.get('id')} - {node.get('name')}")
            print(f"  Keys: {list(node.keys())}")
            if "wdnodes" in node:
                print(f"  wdnodes type: {type(node['wdnodes'])}")
                if node["wdnodes"]:
                    print(f"  wdnodes[0]: {node['wdnodes'][0]}")


if __name__ == "__main__":
    test_get_tree()
