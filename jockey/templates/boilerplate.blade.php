{{--
Title: WPT - {{BLOCK_TITLE}}
Description: {{BLOCK_TITLE}}
Category: custom
Icon: businessperson
Keywords: {{BLOCK_SLUG}}
Mode: auto
Align: center
PostTypes: none
SupportsAlign: center
--}}

@php
use {{NAMESPACE}}\{{CLASS_NAME}};
$section = new {{CLASS_NAME}}(get_field('{{GROUP_SLUG}}'));
@endphp

<section class="{{ $block['classes'] }} " id="{{ $block['id'] }}" data-block="{!! $block['slug'] !!}">

    <div class="relative container py-20 px-10">
{{FIELD_MARKUP}}
    </div>
</section>
