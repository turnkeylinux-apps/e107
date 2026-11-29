e107 - Content Management system
================================

`e107`_ is an Advanced Content Publishing Solution for Website Pages,
Documents, Menus and Links (Content Management System) which gives you a
totally dynamic and professional website "out of the box". It's easily
customized and doesn't require any knowledge of programming languages in
order to use it.

This appliance includes all the standard features in `TurnKey Core`_,
and on top of that:

- e107 configurations:
   
   - Installed from upstream source code to /var/www/e107

     Version 2.3.13 is installed from the official release archive and its
     SHA-256 digest is verified during the build.

     **Security note**: e107 updates require administrator supervision and
     are not installed automatically. Back up the appliance, then use the
     matching v2.x upgrade archive and instructions published in the current
     `e107 release notes`_.

- SSL support out of the box.
- `Adminer`_ administration frontend for MySQL (listening on port
  12322 - uses SSL).
- Postfix MTA (bound to localhost) to allow sending of email (e.g.,
  password recovery).
- Webmin modules for configuring Apache2, PHP, MySQL and Postfix.
- **Gotcha**: When attempting to log in when browsing via IP address,
  you might get an 'Access Denied' error. Use an FQDN instead.

Credentials *(passwords set at first boot)*
-------------------------------------------

-  Webmin, SSH, MySQL: username **root**
-  Adminer: username **adminer**
-  e107: username **admin**

Site address
------------

Enter the hostname or IP address visitors use during first login. The site
stays unavailable until the address and administrator credentials are set.
For unattended setup, provide ``APP_DOMAIN`` along with the administrator
credentials. To change the address later, use Confconsole's Reconfigure menu.
Keep the site URL configured when editing e107 preferences, and add additional
hostnames in Preferences > Trusted Hosts.

.. _e107: https://e107.org/
.. _TurnKey Core: https://www.turnkeylinux.org/core
.. _e107 release notes: https://github.com/e107inc/e107/releases/latest
.. _Adminer: https://www.adminer.org/
