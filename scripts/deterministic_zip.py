"""Write Office zip parts with a fixed timestamp so regeneration is byte-stable."""

from zipfile import ZIP_DEFLATED, ZipInfo

FIXED_DATE = (2024, 2, 1, 0, 0, 0)


def add_bytes(archive, name, data):
    info = ZipInfo(filename=name, date_time=FIXED_DATE)
    info.compress_type = ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def add_xml(archive, name, xml_text):
    payload = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + xml_text
    add_bytes(archive, name, payload.encode('utf-8'))
