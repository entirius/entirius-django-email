# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from email.headerregistry import BaseHeader, HeaderRegistry
from email.policy import EmailPolicy

from django.core.mail import EmailMultiAlternatives

UNSUBSCRIBE = "List-Unsubscribe"


class _UnfoldedHeader(BaseHeader):
    """A header written as one line. Python's default policy turns a word longer than 78 characters (an unsubscribe URL
    with a token) into RFC 2047 encoded words, which mail clients do not read as a URL."""

    max_count = None

    @classmethod
    def parse(cls, value, kwds):
        kwds["decoded"] = str(value)
        kwds["parse_tree"] = None

    def fold(self, *, policy):
        return f"{self.name}: {self}{policy.linesep}"


class ChannelEmailMessage(EmailMultiAlternatives):
    """Writes `List-Unsubscribe` unfolded; other headers keep the default policy. Django before 6.0 (`compat32`) never
    encodes the URL, so its message is left as it is."""

    def message(self, *args, **kwargs):
        message = super().message(*args, **kwargs)
        value = message[UNSUBSCRIBE]
        if value is None or not isinstance(message.policy, EmailPolicy):
            return message
        registry = HeaderRegistry()
        registry.map_to_type(UNSUBSCRIBE.lower(), _UnfoldedHeader)
        policy = message.policy
        del message[UNSUBSCRIBE]
        message.policy = policy.clone(header_factory=registry)
        message[UNSUBSCRIBE] = str(value)
        message.policy = policy
        return message
