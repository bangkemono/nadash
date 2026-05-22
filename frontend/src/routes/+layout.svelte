<script lang="ts">
	import './layout.css';
	import { page } from '$app/stores';
	import { fly } from 'svelte/transition';
	import { setContext } from 'svelte';
	import { History, House, Globe, User, Component, ShieldBan } from 'lucide-svelte';
	import SidebarItem from './sidebarItem.svelte';

	let { children, data } = $props();
	let active = $state(true);
	let lightMode = $state(true);

	setContext('appTheme', {
		get lightMode() { return lightMode; }
	});

	const isLoginPage = $derived($page.url.pathname === '/login');
	const sidebarWidth = $derived(active ? 'w-64' : 'w-20');
	const themeBg = $derived(lightMode ? 'bg-slate-50 text-slate-900' : 'bg-[#030712] text-white');
	const sidebarBg = $derived(lightMode ? 'bg-white border-slate-200' : 'bg-gray-800 border-gray-700');
</script>

<div class="h-screen flex overflow-hidden transition-colors duration-500 {themeBg}">
	{#if !isLoginPage}
		<aside class="h-full border-r transition-all duration-300 {sidebarWidth} {sidebarBg} flex flex-col z-20">
			<div class="h-20 border-b flex items-center w-full transition-colors {lightMode ? 'border-slate-100' : 'border-gray-700'} overflow-hidden">
				<div class="w-20 flex-shrink-0 flex items-center justify-center">
					<button onclick={() => (active = !active)} class="text-blue-500 hover:rotate-12 transition-transform">
						<svg class="h-10 w-10" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
							<path d="M12 2l9 4.9V17.1L12 22 3 17.1V6.9L12 2z" />
							<circle cx="12" cy="12" r="3" class="fill-blue-400/20 stroke-blue-400" />
						</svg>
					</button>
				</div>
				{#if active}
					<div transition:fly={{ x: -10 }} class="flex flex-col whitespace-nowrap overflow-hidden">
						<span class="font-bold tracking-tight text-lg leading-none">WAF DASH</span>
						<span class="text-[10px] text-blue-500 font-black uppercase">Secure Edge</span>
					</div>
				{/if}
			</div>

			<nav class="flex-grow py-6 overflow-y-auto overflow-x-hidden">
				{#if active}
					<div class="px-6 mb-3 text-[10px] font-black uppercase tracking-widest {lightMode ? 'text-slate-400' : 'text-gray-500'}">Navigation</div>
				{/if}
				<ul class="flex flex-col gap-1">
					<SidebarItem {active} {lightMode} label="Dashboard" path="/">
						<House />
					</SidebarItem>
					<SidebarItem {active} {lightMode} label="Sites" path="/sites">
						<Globe />
					</SidebarItem>
					<SidebarItem {active} {lightMode} label="History" path="/history">
						<History />
					</SidebarItem>
					{#if data.user?.role === 'admin'}
						<SidebarItem {active} {lightMode} label="Users" path="/usermgt">
							<User />
						</SidebarItem>
					{/if}
					<SidebarItem {active} {lightMode} label="IP Bans" path="/ipbans">
						<ShieldBan />
					</SidebarItem>
					<SidebarItem {active} {lightMode} label="Modules" path="/modules">
						<Component />
					</SidebarItem>
				</ul>
			</nav>

			<div class="border-t py-6 transition-colors {lightMode ? 'border-slate-100' : 'border-gray-700'} {active ? 'px-6' : 'flex justify-center'} overflow-hidden">
				<div class="flex items-center w-full {active ? '' : 'justify-center'}">
					<div class="h-10 w-10 rounded-full bg-blue-600 flex items-center justify-center font-bold text-white uppercase flex-shrink-0">
						{data.user?.username?.charAt(0) || 'U'}
					</div>
					{#if active}
						<div transition:fly={{ x: -10 }} class="ml-4 truncate">
							<p class="text-[9px] uppercase font-black leading-none mb-1 {lightMode ? 'text-slate-400' : 'text-gray-500'}">Identity</p>
							<p class="text-sm font-bold truncate leading-none uppercase {lightMode ? 'text-slate-800' : 'text-white'}">{data.user?.username || 'User'}</p>
						</div>
					{/if}
				</div>
				{#if active}
					<form action="/logout" method="POST" class="mt-4 w-full">
						<button class="w-full flex items-center justify-center bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/30 py-2 rounded-lg transition-all">
							<span class="text-xs font-black uppercase tracking-widest">Logout</span>
						</button>
					</form>
				{/if}
			</div>
			<div class="px-4 mb-4">
				<button onclick={() => (lightMode = !lightMode)} class="w-full flex items-center gap-3 p-2 rounded-lg transition-colors {lightMode ? 'hover:bg-slate-100 text-slate-600' : 'hover:bg-gray-700 text-gray-400'}">
					<div class="w-10 h-10 flex-shrink-0 flex items-center justify-center">
						{#if lightMode}
							<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20"><path d="M17.293 13.293A8 8 0 016.707 2.707a8.001 8.001 0 1010.586 10.586z"/></svg>
						{:else}
							<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 2a1 1 0 011 1v1a1 1 0 11-2 0V3a1 1 0 011-1zm4 8a4 4 0 11-8 0 4 4 0 018 0zm-.464 4.95l.707.707a1 1 0 001.414-1.414l-.707-.707a1 1 0 00-1.414 1.414zm2.12-10.607a1 1 0 010 1.414l-.706.707a1 1 0 11-1.414-1.414l.707-.707a1 1 0 011.414 0zM17 11a1 1 0 100-2h-1a1 1 0 100 2h1zm-7 4a1 1 0 011 1v1a1 1 0 11-2 0v-1a1 1 0 011-1z" clip-rule="evenodd"/></svg>
						{/if}
					</div>
					{#if active}
						<span class="text-[10px] font-black uppercase tracking-widest">{lightMode ? 'Dark' : 'Light'} Mode</span>
					{/if}
				</button>
			</div>
		</aside>
	{/if}

	<main class="flex-grow overflow-y-auto relative z-0 {isLoginPage ? 'p-0' : 'p-8'}">
		{@render children()}
	</main>
</div>
