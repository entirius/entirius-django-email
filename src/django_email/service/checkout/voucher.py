# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""What the three voucher emails share: the rows of the code box."""


def code_rows(ctx: dict) -> list[tuple[str, str]]:
    """The voucher code, then the PIN when the voucher has one; labels come from the copy model."""
    rows = [(ctx["code_label"], ctx["code"])]
    if ctx["pin"]:
        rows.append((ctx["pin_label"], ctx["pin"]))
    return rows
