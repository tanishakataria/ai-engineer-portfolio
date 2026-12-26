<?php get_header(); ?>
<section class="hero"><div class="wrap">
<h1><?php echo esc_html(get_theme_mod('harbor_headline', 'Build something worth sharing.')); ?></h1>
<p><?php echo esc_html(get_theme_mod('harbor_intro', 'A digital studio for simple, reliable websites and business tools.')); ?></p>
<a class="button" href="#services"><?php esc_html_e('Explore our services', 'harbor-studio'); ?></a>
</div></section>
<section class="section" id="services"><div class="wrap"><h2><?php esc_html_e('What we do', 'harbor-studio'); ?></h2>
<div class="grid">
<article class="card"><h3>Web development</h3><p>Responsive websites with structured content and reusable layouts.</p></article>
<article class="card"><h3>WordPress solutions</h3><p>Custom themes, integrations and maintainable content workflows.</p></article>
<article class="card"><h3>Ongoing care</h3><p>Practical improvements, accessibility and regular site maintenance.</p></article>
</div></div></section>
<?php if (is_page()) { while (have_posts()) { the_post(); ?>
<section class="section"><div class="wrap entry"><?php the_content(); ?></div></section>
<?php } } ?>
<section class="section"><div class="wrap"><h2><?php esc_html_e('Latest articles', 'harbor-studio'); ?></h2><div class="grid">
<?php $news = new WP_Query(array('post_type' => 'post', 'posts_per_page' => 3, 'ignore_sticky_posts' => true));
while ($news->have_posts()) { $news->the_post(); ?>
<article class="card"><?php if (has_post_thumbnail()) { the_post_thumbnail('medium_large'); } ?><h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3><?php the_excerpt(); ?></article>
<?php } wp_reset_postdata(); ?>
</div></div></section>
<?php get_footer(); ?>
