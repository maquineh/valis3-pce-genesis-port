"""Helpers for reading MODE1/2352 tracks as their 2048-byte user data."""

RAW_SECTOR_BYTES = 2352
MODE1_HEADER_BYTES = 16
MODE1_USER_BYTES = 2048
MODE1_SYNC = b'\x00' + b'\xff' * 10 + b'\x00'


def read_mode1_user_sectors(track, first_sector, count):
    """Return consecutive user-data payloads, skipping each raw sector header/ECC."""
    if first_sector < 0 or count < 0:
        raise ValueError('sector and count must be nonnegative')
    end = (first_sector + count) * RAW_SECTOR_BYTES
    if end > len(track):
        raise ValueError('requested sectors extend beyond the raw track')

    output = bytearray(count * MODE1_USER_BYTES)
    for index in range(count):
        sector = first_sector + index
        offset = sector * RAW_SECTOR_BYTES
        header = track[offset:offset + MODE1_HEADER_BYTES]
        if header[:12] != MODE1_SYNC or header[15] != 1:
            raise ValueError('sector %d is not a raw MODE1/2352 sector' % sector)
        start = offset + MODE1_HEADER_BYTES
        payload = track[start:start + MODE1_USER_BYTES]
        if len(payload) != MODE1_USER_BYTES:
            raise ValueError('sector %d has a truncated user-data payload' % sector)
        dest = index * MODE1_USER_BYTES
        output[dest:dest + MODE1_USER_BYTES] = payload
    return bytes(output)
