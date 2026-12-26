<?php
declare(strict_types=1);
ini_set('session.use_strict_mode','1');
session_set_cookie_params(['httponly'=>true,'secure'=>!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off','samesite'=>'Lax']);
session_start();
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header("Content-Security-Policy: default-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'");
header('Cache-Control: no-store');
function h(string $value): string { return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
function input(string $key): string { return is_string($_POST[$key] ?? null) ? trim($_POST[$key]) : ''; }
function token(): string { return $_SESSION['csrf'] ??= bin2hex(random_bytes(32)); }
function field(): string { return '<input type="hidden" name="csrf" value="'.h(token()).'">'; }
function admin(): bool { return !empty($_SESSION['admin']); }
function flash(string $message): never { $_SESSION['flash']=$message; header('Location: /',true,303); exit; }
function db(): PDO {
    static $pdo;
    if (!$pdo) {
        $host=getenv('DB_HOST') ?: '127.0.0.1';
        $name=getenv('DB_NAME') ?: 'harbor';
        $pdo=new PDO("mysql:host=$host;dbname=$name;charset=utf8mb4",getenv('DB_USER') ?: 'harbor',getenv('DB_PASSWORD') ?: '',
            [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,PDO::ATTR_EMULATE_PREPARES=>false]);
    }
    return $pdo;
}
try {
    if ($_SERVER['REQUEST_METHOD'] === 'POST') {
        if (!hash_equals(token(),input('csrf'))) { http_response_code(403); exit('Invalid form token.'); }
        switch(input('action')) {
            case 'login':
                $hash=getenv('ADMIN_PASSWORD_HASH') ?: '';
                if ($hash !== '' && strlen(input('password')) <= 1024 && password_verify(input('password'),$hash)) {
                    session_regenerate_id(true); $_SESSION['admin']=true; unset($_SESSION['csrf']); flash('Signed in.');
                }
                flash('Invalid credentials.');
            case 'logout':
                unset($_SESSION['admin'],$_SESSION['csrf']); session_regenerate_id(true); flash('Signed out.');
            case 'create':
                $name=input('name'); $email=input('email'); $message=input('message');
                if ($name==='' || strlen($name)>120 || !filter_var($email,FILTER_VALIDATE_EMAIL) ||
                    strlen($email)>190 || $message==='' || strlen($message)>2000 || input('website')!=='') {
                    flash('Please provide valid contact details and a message.');
                }
                if (time() - (int)($_SESSION['last_submit'] ?? 0)<30) { flash('Please wait before submitting again.'); }
                $stmt=db()->prepare("INSERT INTO inquiries(name,email,message) VALUES(?,?,?)");
                $stmt->execute([$name,$email,$message]); $_SESSION['last_submit']=time(); flash('Inquiry submitted.');
            case 'status':
                if (!admin()) { http_response_code(403); exit('Access denied.'); }
                $id=filter_var(input('id'),FILTER_VALIDATE_INT,['options'=>['min_range'=>1]]);
                $status=input('status');
                if (!$id || !in_array($status,['new','reviewed','closed'],true)) { flash('Invalid inquiry ID or status.'); }
                $stmt=db()->prepare("UPDATE inquiries SET status=? WHERE id=?"); $stmt->execute([$status,$id]);
                flash('Status saved.');
            default: http_response_code(400); exit('Invalid action.');
        }
    }
    // Authenticated JSON endpoint, returning status metadata rather than contact details.
    if (($_GET['format'] ?? '') === 'json') {
        header('Content-Type: application/json; charset=utf-8');
        if (!admin()) { http_response_code(403); echo json_encode(['error'=>'Access denied']); exit; }
        echo json_encode(db()->query("SELECT id,status,created_at FROM inquiries ORDER BY id DESC LIMIT 100")->fetchAll(),JSON_THROW_ON_ERROR); exit;
    }
    $rows=admin()?db()->query("SELECT id,name,email,message,status,created_at FROM inquiries ORDER BY id DESC LIMIT 100")->fetchAll():[];
} catch (Throwable $e) {
    error_log('Harbor inquiry operation failed: '.get_class($e));
    http_response_code(500); exit('The service is temporarily unavailable. Check application configuration.');
}
$notice=(string)($_SESSION['flash'] ?? ''); unset($_SESSION['flash']);
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Harbor | Inquiry Manager</title><link rel="stylesheet" href="/style.css"></head>
<body><header><div class="wrap"><strong>Harbor / Service Desk</strong><?php if(admin()): ?><form method="post"><?=field()?><input type="hidden" name="action" value="logout"><button>Sign out</button></form><?php endif; ?></div></header>
<main class="wrap"><h1><?=admin()?'Inquiry dashboard':'Contact our service team'?></h1>
<?php if($notice!==''): ?><p class="notice" role="status"><?=h($notice)?></p><?php endif; ?>
<?php if(admin()): ?>
<p>Latest 100 inquiries. <a href="/?format=json">View authenticated JSON metadata</a></p><div class="table-scroll"><table><thead><tr><th>Contact</th><th>Message</th><th>Time</th><th>Status</th></tr></thead><tbody>
<?php foreach($rows as $row): ?><tr><td><?=h($row['name'])?><br><?=h($row['email'])?></td><td><?=h($row['message'])?></td><td><?=h($row['created_at'])?></td><td><form method="post"><?=field()?><input type="hidden" name="action" value="status"><input type="hidden" name="id" value="<?=h((string)$row['id'])?>"><label class="sr-only" for="s<?=h((string)$row['id'])?>">Status</label><select id="s<?=h((string)$row['id'])?>" name="status"><?php foreach(['new','reviewed','closed'] as $s): ?><option value="<?=h($s)?>" <?=$s===$row['status']?'selected':''?>><?=h($s)?></option><?php endforeach;?></select><button>Save</button></form></td></tr><?php endforeach; ?>
</tbody></table></div>
<?php else: ?><div class="grid"><section class="card"><h2>Send an inquiry</h2><form method="post"><?=field()?><input type="hidden" name="action" value="create"><label for="name">Name</label><input id="name" name="name" maxlength="120" required><label for="email">Email</label><input id="email" name="email" maxlength="190" type="email" required><label for="message">Message</label><textarea id="message" name="message" maxlength="2000" required></textarea><div hidden><label>Leave blank<input name="website" tabindex="-1" autocomplete="off"></label></div><button>Submit inquiry</button></form></section>
<section class="card"><h2>Administrator login</h2><p>Authorized staff can review and update inquiries.</p><form method="post"><?=field()?><input type="hidden" name="action" value="login"><label for="password">Password</label><input type="password" id="password" name="password" autocomplete="current-password" required><button>Sign in</button></form></section></div><?php endif;?>
</main></body></html>
