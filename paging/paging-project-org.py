#!/usr/bin/env python3
"""Paging simulator: manual page table plus FIFO and LRU replacement.

Run the script and follow the prompts. At the command prompt type ``help`` to
see the available commands, ``simulate`` to run a reference string through a
replacement policy, or ``exit`` to stop.
"""

DEFAULT_REFERENCE = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]

HELP_TEXT = """
Commands
  status              show which frames are full and which are empty
  show_page_table     print the page -> frame table
  change_page_table   move a page to another frame
  convert_address     translate a relative address into a physical one
  simulate            run a reference string with FIFO or LRU
  help                show this text
  exit                stop the program
"""


def read_int(prompt, minimum=None, maximum=None):
    """Read a whole number, repeating the question until the answer is valid."""
    while True:
        raw = input(prompt).strip()
        if not raw:
            print("  ! an answer is required")
            continue
        try:
            value = int(raw, 10)
        except ValueError:
            print("  ! enter a whole number")
            continue
        if minimum is not None and value < minimum:
            print(f"  ! the value must be at least {minimum}")
            continue
        if maximum is not None and value > maximum:
            print(f"  ! the value must be at most {maximum}")
            continue
        return value


def is_power_of_two(value):
    return value > 0 and value & (value - 1) == 0


def read_page_size():
    while True:
        size = read_int("Page/frame size in bytes (2, 4, 8, 16, ...): ", minimum=2, maximum=65536)
        if not is_power_of_two(size):
            print("  ! the page size must be a power of two (2, 4, 8, 16, ...)")
            continue
        return size


class PageTable:
    """One entry per page, holding the frame the page is loaded into."""

    def __init__(self, page_count, frame_count):
        self.frame_count = frame_count
        self.frames = [None] * page_count

    def assign(self, page, frame):
        """Load ``page`` into ``frame``, swapping out whatever was there."""
        previous = self.frames[page]
        for other in range(len(self.frames)):
            if other != page and self.frames[other] == frame:
                self.frames[other] = previous
        self.frames[page] = frame

    def convert(self, relative_address, page_size):
        """Return (page, frame, physical_address) for a relative address."""
        limit = len(self.frames) * page_size
        if not 0 <= relative_address < limit:
            raise ValueError(f"the address must be between 0 and {limit - 1}")

        page, offset = divmod(relative_address, page_size)
        frame = self.frames[page]
        if frame is None:
            raise ValueError(f"page {page} is not in memory (page fault)")
        return page, frame, frame * page_size + offset

    def show(self):
        print("  page | frame")
        print("  -----+------")
        for page, frame in enumerate(self.frames):
            print(f"  {page:4d} | {'-' if frame is None else frame}")

    def status(self):
        empty, full = [], []
        for frame in range(self.frame_count):
            holders = [page for page, value in enumerate(self.frames) if value == frame]
            if holders:
                full.append(frame)
                print(f"  frame {frame}: page {holders[0]}")
            else:
                empty.append(frame)
                print(f"  frame {frame}: empty")
        print(f"  empty frames: {empty}")
        print(f"  full frames : {full}")


def simulate(reference, frame_count, algorithm):
    """Run ``reference`` through FIFO or LRU and return (faults, rows)."""
    memory = []  # pages in memory, oldest arrival first (FIFO order)
    recent = []  # pages in memory, least recently used first (LRU order)
    faults = 0
    rows = []

    for request in reference:
        if request in memory:
            hit = True
            if algorithm == "lru":
                recent.remove(request)
                recent.append(request)
        else:
            hit = False
            faults += 1
            if len(memory) == frame_count:
                if algorithm == "fifo":
                    victim = memory.pop(0)
                else:
                    victim = recent.pop(0)
                    memory.remove(victim)
            memory.append(request)
            if algorithm == "lru":
                recent.append(request)
        rows.append((request, list(memory), hit))

    return faults, rows


def print_simulation(reference, frame_count, algorithm):
    faults, rows = simulate(reference, frame_count, algorithm)
    width = 3 * frame_count - 1

    print(f"\n{algorithm.upper()}: {frame_count} frames, {len(reference)} references\n")
    print("  step | page | frames" + " " * max(width - 6, 1) + "| result")
    print("  -----+------+" + "-" * (width + 1) + "+-------")

    for step, (request, memory, hit) in enumerate(rows, start=1):
        frames = " ".join(str(page) for page in memory).ljust(width)
        print(f"  {step:4d} | {request:4d} | {frames}| {'hit' if hit else 'fault'}")

    rate = 100.0 * faults / len(reference)
    print(f"\n  page faults: {faults} / {len(reference)}  ({rate:.1f}%)")
    print(f"  hits       : {len(reference) - faults} / {len(reference)}  ({100.0 - rate:.1f}%)")


def read_reference():
    while True:
        raw = input("Reference string (space separated, empty for the classic example): ").strip()
        if not raw:
            return list(DEFAULT_REFERENCE)
        parts = raw.replace(",", " ").split()
        try:
            return [int(part, 10) for part in parts]
        except ValueError:
            print("  ! the reference string must contain whole numbers only")


def main():
    print("Paging simulator\n")

    process_size = read_int("Process size in bytes: ", minimum=1)
    memory_size = read_int("Main memory size in bytes: ", minimum=1)
    page_size = read_page_size()

    if process_size % page_size != 0:
        raise SystemExit(
            f"error: the process size must be a multiple of the page size ({page_size} bytes)"
        )

    page_count = process_size // page_size
    frame_count = memory_size // page_size

    if frame_count == 0:
        raise SystemExit("error: the main memory is smaller than a single frame")
    if page_count > frame_count:
        raise SystemExit(
            f"error: the process needs {page_count} frames but the memory has only {frame_count}"
        )

    table = PageTable(page_count, frame_count)
    print(f"\n{page_count} pages, {frame_count} frames of {page_size} bytes each")

    for page in range(page_count):
        frame = read_int(f"  page {page} -> frame (0-{frame_count - 1}): ", 0, frame_count - 1)
        table.assign(page, frame)

    print("\nType 'help' to list the commands.")

    while True:
        try:
            command = input("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if command in ("exit", "quit"):
            break
        if command in ("help", "?"):
            print(HELP_TEXT, end="")
        elif command == "status":
            table.status()
        elif command == "show_page_table":
            table.show()
        elif command == "change_page_table":
            page = read_int(f"  page (0-{page_count - 1}): ", 0, page_count - 1)
            frame = read_int(f"  frame (0-{frame_count - 1}): ", 0, frame_count - 1)
            table.assign(page, frame)
            print(f"  page {page} is now in frame {frame}")
        elif command == "convert_address":
            address = read_int(f"  relative address (0-{page_count * page_size - 1}): ", 0)
            try:
                page, frame, physical = table.convert(address, page_size)
            except ValueError as error:
                print(f"  ! {error}")
            else:
                print(f"  address {address} -> page {page}, frame {frame}, physical {physical}")
        elif command == "simulate":
            algorithm = ""
            while algorithm not in ("fifo", "lru"):
                algorithm = input("  algorithm (fifo/lru): ").strip().lower()
                if algorithm not in ("fifo", "lru"):
                    print("  ! choose 'fifo' or 'lru'")
            frames = read_int(f"  number of frames (1-{frame_count}): ", 1, frame_count)
            print_simulation(read_reference(), frames, algorithm)
        elif command == "":
            continue
        else:
            print(f"  ! unknown command '{command}' (type 'help')")


if __name__ == "__main__":
    main()
