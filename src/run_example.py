import json

from media_library import InfraiClient, MediaLibrary


def main() -> None:
    library = MediaLibrary(InfraiClient())
    account = library.onboard("acme", "owner@acme.example")
    print(json.dumps({"account": account.__dict__, "next": "run index after objects exist"}))


if __name__ == "__main__":
    main()
