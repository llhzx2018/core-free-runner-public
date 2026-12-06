<?php
declare(strict_types=1);
/* One-case private-safe original WordPress client, exact Draft channel and live Release read.
   Run only in disposable WordPress with an existing trusted injected read credential.
   Never print/copy the credential or persist any retrieved private package. */
ini_set('display_errors','0');
error_reporting(E_ERROR | E_PARSE);
$id = getenv('S01_ID') ?: '';
$root = getenv('S01_WP_ROOT') ?: '';
$manifestPath = getenv('S01_DRAFT_MANIFEST') ?: '';
$manifestName = getenv('S01_MANIFEST_NAME') ?: '';
$expectedVersion = getenv('S01_TARGET_VERSION') ?: '';
$oldVersion = getenv('S01_OLD_VERSION') ?: '';
$expectedSha = getenv('S01_ASSET_SHA256') ?: '';
$expectedSize = (int)(getenv('S01_ASSET_BYTES') ?: '0');
$expectedId = (int)(getenv('S01_ASSET_ID') ?: '0');
$step = 'PREP';
try {
    if (!in_array($id,['A101','A102','A103'],true)) throw new RuntimeException('INPUT');
    if (!is_file($root.'/wp-load.php') || !is_file($manifestPath)) throw new RuntimeException('INPUT');
    if (strlen((string)getenv('VF_PRIVATE_READ_TOKEN')) < 20) throw new RuntimeException('SECRET_UNAVAILABLE');
    $raw = file_get_contents($manifestPath);
    $manifest = json_decode($raw,true,64,JSON_THROW_ON_ERROR);
    if ($manifest['target_version']!==$expectedVersion || $manifest['from_versions']!==[$oldVersion] ||
        $manifest['asset_sha256']!==$expectedSha || $manifest['asset_bytes']!==$expectedSize ||
        $manifest['repository']!=='llhzx2018/'.getenv('S01_REPO')) throw new RuntimeException('DRAFT_IDENTITY');
    $_SERVER['HTTP_HOST']='127.0.0.1';
    $_SERVER['SERVER_NAME']='127.0.0.1';
    $_SERVER['REQUEST_METHOD']='GET';
    $_SERVER['HTTPS']='off';
    $step = 'WORDPRESS_BOOT';
    require_once $root.'/wp-load.php';
    require_once ABSPATH.'wp-admin/includes/plugin.php';
    if (!function_exists('add_filter') || !function_exists('wp_remote_get')) throw new RuntimeException('NOT_WP');
    $step = 'ORIGINAL_INSTALL';
    if ($id==='A101') {
        $base=$root.'/wp-content/themes/vf-tools-theme';
        $step='THEME_READ_INSTALLED_HEADER';
        $actual=(string)wp_get_theme('vf-tools-theme')->get('Version');
        if ($actual!==$oldVersion) throw new RuntimeException('OLD_THEME_VERSION');
        $step='THEME_ORIGINAL_UPDATE_CLASSES';
        $updateBase=$base.'/src/inc/update';
        /* Load only the exact *issued* updater classes: never mutate the package,
           and avoid unrelated UI/bootstrap registrations in this read-only proof. */
        foreach ([
            'class-vf-theme-update-contract-v1.php',
            'class-vf-wp-update-credential-v1.php',
            'class-vf-theme-update-package-v1.php',
            'class-vf-theme-update-source-v1.php',
            'class-vf-theme-update-client-v1.php',
        ] as $file) {
            if (!is_file($updateBase.'/'.$file)) throw new RuntimeException('OLD_UPDATER_FILE_MISSING');
            require_once $updateBase.'/'.$file;
        }
        $step='THEME_ORIGINAL_CONSTRUCTOR';
        $source=new VF_Theme_Update_Source_V1($oldVersion);
        $client=new VF_Theme_Update_Client_V1($oldVersion);
        $locator='vf-tools-theme';
    } elseif ($id==='A102') {
        $base=$root.'/wp-content/plugins/vf-ops';
        if (!is_file($base.'/vf-ops.php')) throw new RuntimeException('OLD_PLUGIN');
        $activation=activate_plugin('vf-ops/vf-ops.php');
        if (is_wp_error($activation)) throw new RuntimeException('OLD_OPS_ACTIVATION');
        require_once $base.'/vf-ops.php';
        if (!defined('VF_OPS_VERSION') || VF_OPS_VERSION!==$oldVersion) throw new RuntimeException('OLD_PLUGIN_VERSION');
        $source=new VF_Ops_Update_Source_V1($oldVersion);
        $client=new VF_Ops_Update_Client_V1($oldVersion);
        $locator='vf-ops/vf-ops.php';
    } else {
        $base=$root.'/wp-content/plugins/vf-tool-m3u8';
        if (!is_file($base.'/vf-tool-m3u8.php')) throw new RuntimeException('OLD_PLUGIN');
        $activation=activate_plugin('vf-tool-m3u8/vf-tool-m3u8.php');
        if (is_wp_error($activation)) throw new RuntimeException('OLD_M3U8_ACTIVATION');
        require_once $base.'/vf-tool-m3u8.php';
        if (!defined('VF_TOOL_M3U8_VERSION') || VF_TOOL_M3U8_VERSION!==$oldVersion) throw new RuntimeException('OLD_PLUGIN_VERSION');
        $source=new VF_M3U8_Update_Source_V1($oldVersion);
        $client=new VF_M3U8_Update_Client_V1($oldVersion);
        $locator='vf-tool-m3u8/vf-tool-m3u8.php';
    }
    echo $id."_REAL_ISSUED_OLD_WORDPRESS_RUNTIME=PASS\n";
    /* Only redirect the exact existing main-channel read, inside this isolated site,
       to the actual immutable Draft manifest. Release/asset GETs remain live. */
    $step='DRAFT_MANIFEST_READ';
    $manifestUrl='https://api.github.com/repos/llhzx2018/core-updates/contents/projects/'.$manifestName.'?ref=main';
    $interceptions=0;
    add_filter('pre_http_request', static function ($pre,$args,$url) use($manifestUrl,$raw,&$interceptions) {
        if ($url!==$manifestUrl) return $pre;
        $interceptions++;
        return ['headers'=>['content-type'=>'application/json'],
                'body'=>$raw,'response'=>['code'=>200,'message'=>'OK'],
                'cookies'=>[],'filename'=>null];
    }, 1, 3);
    $m=$source->manifest(true);
    if (is_wp_error($m)) throw new RuntimeException('MANIFEST_'.$m->get_error_code());
    if ($interceptions<1 || $m['target_version']!==$expectedVersion) throw new RuntimeException('MANIFEST_NOT_DRAFT');
    echo $id."_ORIGINAL_CLIENT_DRAFT_MANIFEST=PASS\n";
    $step='LIVE_RELEASE';
    $rel=$source->release($m);
    if (is_wp_error($rel)) throw new RuntimeException('RELEASE_'.$rel->get_error_code());
    if ((int)$rel['asset_bytes']!==$expectedSize || (string)$rel['asset_sha256']!==$expectedSha ||
        (string)$rel['target_version']!==$expectedVersion) throw new RuntimeException('LIVE_RELEASE_IDENTITY');
    $parsed=parse_url($rel['asset_api_url']);
    if (($parsed['scheme']??'')!=='https' || ($parsed['host']??'')!=='api.github.com' ||
        ($parsed['path']??'')!=='/repos/llhzx2018/'.getenv('S01_REPO').'/releases/assets/'.$expectedId) throw new RuntimeException('ASSET_URL');
    echo $id."_ORIGINAL_CLIENT_LIVE_PRIVATE_RELEASE=PASS\n";
    $step='ORIGINAL_NATIVE_OFFER';
    $transient=(object)['response'=>[]];
    $response=$id==='A101'?$client->inject_theme_update($transient):$client->inject_plugin_update($transient);
    if ($id==='A101') {
        $offer=$response->response[$locator]??null;
        $version=is_array($offer)?($offer['new_version']??''):null;
        $package=is_array($offer)?($offer['package']??''):null;
    } else {
        $offer=$response->response[$locator]??null;
        $version=is_object($offer)?($offer->new_version??''):null;
        $package=is_object($offer)?($offer->package??''):null;
    }
    if ($version!==$expectedVersion || $package!==$rel['asset_api_url']) throw new RuntimeException('NATIVE_OFFER');
    echo $id."_ORIGINAL_CLIENT_DRAFT_NATIVE_WP_OFFER=PASS\n";
    $step='LIVE_PRIVATE_DOWNLOAD';
    $temp=$source->download($rel);
    if (is_wp_error($temp)) throw new RuntimeException('ASSET_'.$temp->get_error_code());
    if (!is_string($temp) || !is_file($temp)) throw new RuntimeException('ASSET_NO_FILE');
    try {
        if (filesize($temp)!==$expectedSize || hash_file('sha256',$temp)!==$expectedSha) throw new RuntimeException('ASSET_BYTES');
        echo $id."_ORIGINAL_CLIENT_REAL_REMOTE_ZIP_SHA256=PASS\n";
    } finally { @unlink($temp); }
    echo $id."_DRAFT_DISCOVERY_AND_REAL_PRIVATE_ASSET=PASS\n";
} catch (Throwable $e) {
    $kind=$e instanceof RuntimeException ? preg_replace('/[^A-Z0-9_]/','',strtoupper($e->getMessage())) : 'RUNTIME';
    if (strlen($kind)>100) $kind='GENERIC';
    $symbol='';
    if ($e instanceof Error && preg_match('/(?:undefined function|Class|undefined method)\\s+([A-Za-z_][A-Za-z0-9_\\\\:]*)/', $e->getMessage(), $match)) $symbol=$match[1];
    fwrite(STDERR,$id."_DRAFT_PROBE=FAIL;STAGE=".$step.";CLASS=".get_class($e).";KIND=".$kind.($symbol!==''?";SYMBOL=".$symbol:'')."\n");
    exit(1);
}
