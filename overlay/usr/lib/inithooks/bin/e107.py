#!/usr/bin/python3
"""Set e107 administrator credentials and site address.

Option:
    --pass=     unless provided, will ask interactively
    --email=    unless provided, will ask interactively
    --domain=   optional hostname or HTTP(S) URL for the site

"""

import sys
import getopt
import ipaddress
import os
import re
import subprocess
import time
from urllib.parse import urlsplit
from mysqlconf import MySQL

from libinithooks import inithooks_cache
from libinithooks.dialog_wrapper import Dialog

READY = '/var/lib/turnkey-e107/site-address-configured'

def usage(s=None):
    if s:
        print("Error:", s, file=sys.stderr)
    print("Syntax: %s [options]" % sys.argv[0], file=sys.stderr)
    print(__doc__, file=sys.stderr)
    sys.exit(1)


def site_url(value):
    """Validate an explicitly supplied root site address."""
    value = value.strip()
    if not value or value.upper() == 'DEFAULT':
        return ''
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('Enter an address without whitespace or control characters.')
    if '?' in value or '#' in value:
        raise ValueError('Enter an address without a query or fragment.')
    if not re.match(r'^https?://', value, re.IGNORECASE):
        value = 'https://' + value
    try:
        url = urlsplit(value)
        host = url.hostname
        port = url.port
    except ValueError as exc:
        raise ValueError('Enter a valid hostname or IP address.') from exc
    if (url.scheme.lower() not in ('http', 'https') or not host or
            url.username is not None or url.password is not None or
            url.path not in ('', '/') or url.query or url.fragment or
            (port is not None and not 1 <= port <= 65535)):
        raise ValueError('Enter a hostname or IP address without a path.')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if (len(host) > 253 or not all(
                re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', part)
                for part in host.rstrip('.').split('.'))):
            raise ValueError('Enter a valid hostname or IP address.')
    return value.rstrip('/') + '/'


def preference(action, value=None):
    command = ['runuser', '-u', 'www-data', '--', '/usr/bin/php',
               '/usr/lib/inithooks/bin/e107-siteurl.php', action]
    if value is not None:
        command.append(value)
    return subprocess.run(command, text=True, stdout=subprocess.PIPE,
                          check=True).stdout.strip()


def main():
    try:
        opts, args = getopt.gnu_getopt(sys.argv[1:], "h",
                                       ['help', 'pass=', 'email=', 'domain='])
    except getopt.GetoptError as e:
        usage(e)

    password = ""
    email = ""
    domain = ""
    for opt, val in opts:
        if opt in ('-h', '--help'):
            usage()
        elif opt == '--pass':
            password = val
        elif opt == '--email':
            email = val
        elif opt == '--domain':
            domain = val

    configure_account = True
    prompt_site = bool(os.environ.get('_TURNKEY_INIT') and sys.stdin.isatty()
                       and (not domain or domain.upper() == 'DEFAULT'))
    if os.environ.get('_TURNKEY_RECONFIGURE'):
        d = Dialog('TurnKey Linux - Reconfigure')
        choice = d.menu('e107 settings', 'Choose the setting to change.',
                        [('account', 'Administrator password and email'),
                         ('address', 'Site address')])
        configure_account = choice == 'account'
        password = ''
        email = ''
        domain = ''
        prompt_site = choice == 'address'

    if prompt_site:
        if 'd' not in locals():
            d = Dialog('TurnKey Linux - First boot configuration')
        current = preference('get')
        try:
            current = site_url(current)
        except ValueError:
            current = ''
        while True:
            value = d.get_input(
                'e107 site address',
                'Enter the hostname or IP address visitors will use. '
                'This enables e107 host validation. Add other names under '
                'Preferences > Trusted Hosts.', current)
            try:
                domain = site_url(value) or current
                if not domain:
                    raise ValueError('Enter the hostname or IP address visitors will use.')
                break
            except ValueError as exc:
                d.error(str(exc))
    else:
        try:
            domain = site_url(domain)
        except ValueError as exc:
            print('Invalid e107 site address:', exc, file=sys.stderr)
            sys.exit(1)

    if domain:
        preference('set', domain)
        inithooks_cache.write('APP_DOMAIN', domain)

    if not configure_account:
        return

    if not password:
        d = Dialog('TurnKey Linux - First boot configuration')
        password = d.get_password(
            "e107 Password",
            "Enter new password for the e107 'admin' account.")

    if not email:
        if 'd' not in locals():
            d = Dialog('TurnKey Linux - First boot configuration')

        email = d.get_email(
            "e107 Email",
            "Enter email address for the e107 'admin' account.",
            "admin@example.com")

    inithooks_cache.write('APP_EMAIL', email)

    password_hash = subprocess.run(
        ["/usr/bin/php", "-r",
         "echo password_hash(stream_get_contents(STDIN), PASSWORD_DEFAULT);"],
        input=password,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    if not password_hash.startswith("$2y$"):
        raise RuntimeError("e107 password hashing failed")
    timestamp = int(time.time())

    m = MySQL()
    m.execute('UPDATE e107.e107_user SET user_password=%s WHERE user_loginname=\"admin\";', (password_hash,))
    m.execute('UPDATE e107.e107_user SET user_email=%s WHERE user_loginname=\"admin\";', (email,))
    m.execute('UPDATE e107.e107_user SET user_pwchange=%s WHERE user_loginname=\"admin\";', (timestamp,))

    # Keep the public site gated until both credentials and a real site
    # address have been saved. Headless temporary defaults have no address.
    try:
        saved = site_url(preference('get'))
    except ValueError:
        saved = ''
    if domain and saved != domain:
        raise RuntimeError('The e107 site address could not be confirmed; retry setup.')
    if saved:
        fd = os.open(READY, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        os.close(fd)

if __name__ == "__main__":
    main()
