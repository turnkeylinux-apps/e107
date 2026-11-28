<?php
// Use e107's preference API to preserve unrelated site settings.
if (!chdir('/var/www/e107')) {
    fwrite(STDERR, "Unable to open the e107 installation.\n");
    exit(1);
}
require 'class2.php';
$config = e107::getConfig();
if ($argc === 2 && $argv[1] === 'get') {
    echo $config->get('siteurl');
    exit(0);
}
if ($argc === 3 && $argv[1] === 'set') {
    $config->set('siteurl', $argv[2]);
    if ($config->save(false, false, false) !== false) {
        exit(0);
    }
}
fwrite(STDERR, "Unable to update the e107 site address.\n");
exit(1);
