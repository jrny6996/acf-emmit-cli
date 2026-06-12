{{--
Title: WPT - Custom3
Description: Custom3
Category: custom
Icon: businessperson
Keywords: custom3
Mode: auto
Align: center
PostTypes: none
SupportsAlign: center
--}}

@php
use App\Blocks\Types\Custom3;
$section = new Custom3(get_field('custom3'));
@endphp

<section class="{{ $block['classes'] }} " id="{{ $block['id'] }}" data-block="{!! $block['slug'] !!}">

    <div class="relative container py-20 px-10">
        @if(!empty($section->heading))
        <h2>{{ $section->heading }}</h2>
        @endif

        @if(!empty($section->description))
        <div class="richtext">
            {!! $section->description !!}
        </div>
        @endif

        @if(!empty($section->items))
        <div class="repeater-items">
            @foreach($section->items as $itemsItem)
                @if(!empty($itemsItem->heading))
                <h2>{{ $itemsItem->heading }}</h2>
                @endif
            @endforeach
        </div>
        @endif
    </div>
</section>

