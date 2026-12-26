<?php get_header(); ?>
<section class="section"><div class="wrap">
<?php if (is_singular()) { while (have_posts()) { the_post(); ?>
<article class="entry"><h1><?php the_title(); ?></h1><?php if (has_post_thumbnail()) { the_post_thumbnail('large'); } ?><?php the_content(); ?><?php wp_link_pages(); ?></article>
<?php } } else { ?>
<h1 class="content-title"><?php if (is_search()) { printf(esc_html__('Results for: %s', 'harbor-studio'), esc_html(get_search_query(false))); } elseif (is_archive()) { the_archive_title(); } else { esc_html_e('Articles', 'harbor-studio'); } ?></h1>
<?php if (have_posts()) { ?><div class="grid"><?php while (have_posts()) { the_post(); ?>
<article class="card"><h2><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2><?php if (has_post_thumbnail()) { the_post_thumbnail('medium_large'); } ?><?php the_excerpt(); ?></article>
<?php } ?></div>
<?php if (!have_posts() && !get_query_var('paged')) { /* Empty or finished loop; pagination below handles archives. */ } ?>
<?php the_posts_pagination(); } ?>
</div></section>
<?php get_footer(); ?>
