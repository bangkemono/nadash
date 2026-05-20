<script lang="ts">
	let { active, label, path = '#', lightMode, children } = $props();
</script>

<li class="w-full group cursor-pointer transition-colors {lightMode ? 'text-slate-600 hover:text-blue-600' : 'text-slate-400 hover:text-blue-400'}">
	<a href={path} class="flex items-center w-full h-full {active ? 'px-6' : 'justify-center'} py-2 transition-all duration-300">
		<div class="w-10 h-10 flex-shrink-0 rounded-xl flex items-center justify-center transition-all border border-transparent {lightMode ? 'bg-slate-100 group-hover:bg-blue-50 group-hover:border-blue-200' : 'bg-gray-700/50 group-hover:bg-gray-700 group-hover:border-gray-600'}">
			{@render children?.()}
		</div>
		{#if active}
			<div transition:fly={{ x: -10, duration: 200 }} class="ml-4 font-semibold whitespace-nowrap overflow-hidden">
				{label}
			</div>
		{/if}
	</a>
</li>
