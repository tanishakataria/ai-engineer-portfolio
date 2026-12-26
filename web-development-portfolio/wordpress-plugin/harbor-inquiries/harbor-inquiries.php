<?php
/*
Plugin Name: Harbor Inquiries
Description: Service inquiry form, admin management and authenticated REST endpoints.
Version: 1.0.0
Author: Tanisha Kataria
*/
if (!defined('ABSPATH')) { exit; }
function harinq_table() { global $wpdb; return $wpdb->prefix . 'harbor_inquiries'; }
function harinq_install() {
    global $wpdb;
    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    $table = harinq_table();
    $collate = $wpdb->get_charset_collate();
    dbDelta("CREATE TABLE $table (
        id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
        name varchar(120) NOT NULL,
        email varchar(190) NOT NULL,
        message text NOT NULL,
        status varchar(20) NOT NULL DEFAULT 'new',
        created_at datetime NOT NULL,
        PRIMARY KEY  (id),
        KEY status_created (status,created_at)
    ) $collate;");
}
register_activation_hook(__FILE__, 'harinq_install');
function harinq_shortcode() {
    $state = isset($_GET['harbor_notice']) && is_string($_GET['harbor_notice']) ? sanitize_key(wp_unslash($_GET['harbor_notice'])) : '';
    ob_start();
    if ($state === 'sent') { echo '<p role="status">Thank you. Your inquiry was received.</p>'; }
    if ($state === 'error') { echo '<p role="alert">Unable to submit. Please check the fields or try again later.</p>'; }
    ?>
    <form action="<?php echo esc_url(admin_url('admin-post.php')); ?>" method="post">
        <input type="hidden" name="action" value="harinq_submit">
        <?php wp_nonce_field('harinq_submit', 'harinq_nonce'); ?>
        <p><label for="hi-name">Name</label><input id="hi-name" name="name" maxlength="120" required></p>
        <p><label for="hi-email">Email</label><input id="hi-email" name="email" type="email" maxlength="190" required></p>
        <p><label for="hi-message">How can we help?</label><textarea id="hi-message" name="message" maxlength="2000" required></textarea></p>
        <p hidden><label>Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label></p>
        <button type="submit">Send inquiry</button>
    </form>
    <?php return ob_get_clean();
}
add_shortcode('harbor_inquiry', 'harinq_shortcode');
function harinq_post($key) {
    return isset($_POST[$key]) && is_string($_POST[$key]) ? wp_unslash($_POST[$key]) : '';
}
function harinq_submit() {
    global $wpdb;
    $back = wp_get_referer() ?: home_url('/');
    $back = remove_query_arg('harbor_notice', $back);
    $result = 'error';
    if (wp_verify_nonce(sanitize_text_field(harinq_post('harinq_nonce')), 'harinq_submit') && harinq_post('website') === '') {
        $name = sanitize_text_field(harinq_post('name'));
        $email = sanitize_email(harinq_post('email'));
        $message = sanitize_textarea_field(harinq_post('message'));
        // Basic best-effort cooldown. Use robust anti-spam controls before public deployment.
        $ip = isset($_SERVER['REMOTE_ADDR']) ? (string) $_SERVER['REMOTE_ADDR'] : '';
        $key = 'harinq_rate_' . hash_hmac('sha256', $ip, wp_salt('nonce'));
        if ($name !== '' && strlen($name) <= 120 && is_email($email) && strlen($email) <= 190 &&
            $message !== '' && strlen($message) <= 2000 && !get_transient($key)) {
            $ok = $wpdb->insert(harinq_table(), array('name'=>$name,'email'=>$email,'message'=>$message,
                'status'=>'new','created_at'=>current_time('mysql', true)), array('%s','%s','%s','%s','%s'));
            if ($ok !== false) { set_transient($key, 1, 30); $result = 'sent'; }
        }
    }
    wp_safe_redirect(add_query_arg('harbor_notice', $result, $back));
    exit;
}
add_action('admin_post_harinq_submit','harinq_submit');
add_action('admin_post_nopriv_harinq_submit','harinq_submit');
function harinq_admin_menu() { add_menu_page('Harbor Inquiries','Inquiries','manage_options','harbor-inquiries','harinq_admin_page','dashicons-email'); }
add_action('admin_menu','harinq_admin_menu');
function harinq_admin_page() {
    if (!current_user_can('manage_options')) { wp_die('Access denied', '', array('response'=>403)); }
    global $wpdb;
    $table = harinq_table();
    $rows = $wpdb->get_results("SELECT id,name,email,message,status,created_at FROM $table ORDER BY id DESC LIMIT 100");
    echo '<div class="wrap"><h1>Service inquiries</h1><p>Latest 100 inquiries. Times are UTC.</p><table class="widefat striped"><thead><tr><th>ID</th><th>Contact</th><th>Message</th><th>Status</th><th>Created</th><th>Update</th></tr></thead><tbody>';
    foreach ($rows as $row) {
        echo '<tr><td>'.esc_html($row->id).'</td><td>'.esc_html($row->name).'<br>'.esc_html($row->email).'</td><td>'.esc_html($row->message).'</td><td>'.esc_html($row->status).'</td><td>'.esc_html($row->created_at).'</td><td>';
        echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="harinq_status"><input type="hidden" name="id" value="'.esc_attr($row->id).'">';
        wp_nonce_field('harinq_status_'.$row->id, 'harinq_nonce');
        echo '<label><span class="screen-reader-text">New status</span><select name="status">';
        foreach (array('new','reviewed','closed') as $status) { echo '<option value="'.esc_attr($status).'" '.selected($status,$row->status,false).'>'.esc_html($status).'</option>'; }
        echo '</select></label> <button class="button">Save</button></form></td></tr>';
    }
    echo '</tbody></table></div>';
}
function harinq_set_status($id,$status) {
    global $wpdb;
    if ($id <= 0 || !in_array($status,array('new','reviewed','closed'),true)) { return new WP_Error('invalid','Invalid inquiry or status',array('status'=>400)); }
    $table=harinq_table();
    if (!$wpdb->get_var($wpdb->prepare("SELECT id FROM $table WHERE id=%d",$id))) { return new WP_Error('missing','Inquiry not found',array('status'=>404)); }
    if ($wpdb->update($table,array('status'=>$status),array('id'=>$id),array('%s'),array('%d')) === false) { return new WP_Error('db','Unable to update',array('status'=>500)); }
    return true;
}
function harinq_admin_status() {
    if (!current_user_can('manage_options')) { wp_die('Access denied','',array('response'=>403)); }
    $id=absint(harinq_post('id'));
    check_admin_referer('harinq_status_'.$id,'harinq_nonce');
    $result=harinq_set_status($id,sanitize_key(harinq_post('status')));
    if (is_wp_error($result)) { wp_die(esc_html($result->get_error_message())); }
    wp_safe_redirect(admin_url('admin.php?page=harbor-inquiries')); exit;
}
add_action('admin_post_harinq_status','harinq_admin_status');
function harinq_rest_permission() { return current_user_can('manage_options'); }
function harinq_rest_list($request) {
    global $wpdb;
    $table=harinq_table();
    // Only non-contact metadata is returned; administrators manage full details in wp-admin.
    $limit=min(100,max(1,absint($request->get_param('limit') ?: 20)));
    return rest_ensure_response($wpdb->get_results($wpdb->prepare("SELECT id,status,created_at FROM $table ORDER BY id DESC LIMIT %d",$limit),ARRAY_A));
}
function harinq_rest_status($request) {
    $id=absint($request->get_param('id'));
    $raw=$request->get_param('status');
    $result=harinq_set_status($id,is_string($raw)?sanitize_key($raw):'');
    return is_wp_error($result) ? $result : rest_ensure_response(array('id'=>$id,'status'=>sanitize_key($raw)));
}
function harinq_register_routes() {
    register_rest_route('harbor/v1','/inquiries',array('methods'=>'GET','callback'=>'harinq_rest_list','permission_callback'=>'harinq_rest_permission'));
    register_rest_route('harbor/v1','/inquiries/(?P<id>\d+)',array('methods'=>'PATCH','callback'=>'harinq_rest_status','permission_callback'=>'harinq_rest_permission'));
}
add_action('rest_api_init','harinq_register_routes');
