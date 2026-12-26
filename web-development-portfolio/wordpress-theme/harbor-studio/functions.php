<?php
if (!defined('ABSPATH')) { exit; }
function harbor_studio_setup() {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support('custom-logo');
    add_theme_support('automatic-feed-links');
    add_theme_support('html5', array('search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script'));
    register_nav_menus(array('primary' => __('Primary navigation', 'harbor-studio')));
}
add_action('after_setup_theme', 'harbor_studio_setup');
function harbor_studio_assets() {
    wp_enqueue_style('harbor-studio', get_stylesheet_uri(), array(), wp_get_theme()->get('Version'));
}
add_action('wp_enqueue_scripts', 'harbor_studio_assets');
function harbor_studio_customize($customizer) {
    $customizer->add_section('harbor_hero', array('title' => __('Homepage introduction', 'harbor-studio')));
    $customizer->add_setting('harbor_headline', array('default' => 'Build something worth sharing.', 'sanitize_callback' => 'sanitize_text_field'));
    $customizer->add_control('harbor_headline', array('section' => 'harbor_hero', 'label' => __('Headline', 'harbor-studio'), 'type' => 'text'));
    $customizer->add_setting('harbor_intro', array('default' => 'A digital studio for simple, reliable websites and business tools.', 'sanitize_callback' => 'sanitize_textarea_field'));
    $customizer->add_control('harbor_intro', array('section' => 'harbor_hero', 'label' => __('Introduction', 'harbor-studio'), 'type' => 'textarea'));
}
add_action('customize_register', 'harbor_studio_customize');
