<!doctype html>
<html <?php language_attributes(); ?>>
<head><meta charset="<?php bloginfo('charset'); ?>"><meta name="viewport" content="width=device-width, initial-scale=1"><?php wp_head(); ?></head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="skip-link" href="#main"><?php esc_html_e('Skip to content', 'harbor-studio'); ?></a>
<header class="site-header"><div class="wrap header-inner">
    <?php if (has_custom_logo()) { the_custom_logo(); } else { ?>
        <a class="brand" href="<?php echo esc_url(home_url('/')); ?>"><?php echo esc_html(get_bloginfo('name')); ?></a>
    <?php } ?>
    <nav aria-label="<?php esc_attr_e('Primary navigation', 'harbor-studio'); ?>">
        <?php wp_nav_menu(array('theme_location' => 'primary', 'container' => false, 'menu_class' => 'nav-menu', 'fallback_cb' => 'wp_page_menu')); ?>
    </nav>
</div></header>
<main id="main">
