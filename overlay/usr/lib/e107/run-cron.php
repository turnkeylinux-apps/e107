<?php
// Bootstrap e107 in CLI mode and use its current scheduler token on each run.
$_E107['cli'] = true;
$_E107['debug'] = false;
$_E107['no_online'] = true;
$_E107['no_forceuserupdate'] = true;
$_E107['no_menus'] = true;
$_E107['allow_guest'] = true;
$_E107['no_maintenance'] = true;
chdir('/var/www/e107');
require_once 'class2.php';
$config = e107::getConfig();
$token = $config->get('e_cron_pwd');
if (!$token) {
    $token = bin2hex(random_bytes(32));
    $config->set('e_cron_pwd', $token);
    if ($config->save(false, false, false) === false) {
        fwrite(STDERR, "Unable to configure the e107 scheduler token.\n");
        exit(1);
    }
}
$_SERVER['argv'][1] = $token;
require '/var/www/e107/cron.php';
