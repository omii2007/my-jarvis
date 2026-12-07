from app.web_search.webpage_reader import WebpageReader


def main():

    reader = WebpageReader()

    url = input("Enter a webpage URL: ").strip()

    print("\nDownloading webpage...")

    try:

        result = reader.read(url)

        print("\n" + "=" * 60)
        print("WEBPAGE CONTENT")
        print("=" * 60)

        print("\nURL:", result["url"])

        print("\nExtracted text:")

        print(result["text"])

        print("\nExtracted characters:", len(result["text"]))

    except Exception as error:

        print("\nWEBPAGE READING FAILED")
        print(error)


if __name__ == "__main__":
    main()