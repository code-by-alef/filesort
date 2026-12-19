import sys


if __name__ == "__main__":
    if len(sys.argv) == 1:
        from desktop import main
    else:
        from organizer import main

    sys.exit(main())
