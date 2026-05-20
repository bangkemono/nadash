<script lang="ts">
	import { fade, fly } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';

	let { form } = $props();
	let visible = $state(false);
	let loading = $state(false);

	onMount(() => { visible = true; });

	const handleLogin = () => {
		loading = true;
		return async ({ result, update }: any) => {
			if (result.type === 'success') {
				await update();
				await new Promise(r => setTimeout(r, 500));
				visible = false;
				await new Promise(r => setTimeout(r, 500));
				goto('/');
			} else {
				loading = false;
				await update();
			}
		};
	};
</script>

<div class="min-h-screen w-full flex items-center justify-center bg-[#030712] p-4 font-sans relative overflow-hidden">
	{#if visible}
		<div in:fly={{ y: 20, duration: 800 }}
			class="w-full max-w-[960px] h-[720px] grid grid-cols-1 md:grid-cols-2 bg-[#0B0F19] rounded-3xl shadow-2xl border border-white/5 overflow-hidden relative z-10">
			<div class="hidden md:flex flex-col justify-between p-10 relative overflow-hidden bg-gray-900">
				<div class="absolute inset-0 bg-gradient-to-br from-blue-600 via-blue-900 to-gray-900 opacity-90"></div>
				<div class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-blue-500 rounded-full blur-[80px] opacity-60 animate-pulse"></div>
				<div class="relative z-10 flex items-center gap-3">
					<div class="w-10 h-10 bg-white/10 backdrop-blur-md rounded-xl flex items-center justify-center border border-white/20">
						<svg class="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
							<path d="M12 2l9 4.9V17.1L12 22 3 17.1V6.9L12 2z" />
							<circle cx="12" cy="12" r="3" class="fill-white/20 stroke-white" />
						</svg>
					</div>
					<span class="text-xl font-bold text-white tracking-wide">WAF DASH</span>
				</div>
				<div class="relative z-10 space-y-4">
					<h2 class="text-3xl font-bold text-white leading-tight">Secure Edge.<br/>Real-time Protection.</h2>
					<p class="text-blue-100/70 text-sm max-w-xs">Web application firewall with real-time threat detection and analysis.</p>
					<div class="flex gap-2 pt-4">
						<div class="w-8 h-1 bg-white rounded-full"></div>
						<div class="w-2 h-1 bg-white/30 rounded-full"></div>
						<div class="w-2 h-1 bg-white/30 rounded-full"></div>
					</div>
				</div>
			</div>

			<div class="flex flex-col justify-center p-8 md:p-12 lg:p-16 relative">
				<div class="mb-2">
					<h1 class="text-3xl font-bold text-white tracking-tight mb-2">Sign In</h1>
					<p class="text-gray-400 text-sm">Enter your credentials to access the dashboard.</p>
				</div>

				<form method="POST" class="space-y-5" use:enhance={handleLogin}>
					<div class="h-6 mb-2">
						{#if form?.error}
							<p in:fade class="text-red-400 text-xs flex items-center gap-2">
								<span class="w-1.5 h-1.5 bg-red-500 rounded-full"></span> {form.error}
							</p>
						{/if}
					</div>

					<div class="space-y-1.5 group">
						<div class="relative">
							<input class="w-full bg-[#131722] text-white text-sm rounded-xl border border-gray-800 p-3.5 outline-none focus:border-blue-500/50 focus:ring-4 focus:ring-blue-500/10 transition-all placeholder:text-gray-600" type="text" id="username" name="username" placeholder="Username" autocomplete="off">
						</div>
					</div>

					<div class="space-y-1.5 group">
						<div class="relative">
							<input class="w-full bg-[#131722] text-white text-sm rounded-xl border border-gray-800 p-3.5 outline-none focus:border-blue-500/50 focus:ring-4 focus:ring-blue-500/10 transition-all placeholder:text-gray-600" type="password" id="password" name="password" placeholder="Password">
						</div>
					</div>

					<div class="pt-2">
						<button class="w-full h-11 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-400 text-white font-bold rounded-xl transition-all shadow-[0_4px_20px_rgba(59,130,246,0.3)] active:scale-[0.98] flex items-center justify-center gap-2">
							{#if loading}
								<svg class="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
									<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
									<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
								</svg>
								Authenticating...
							{:else}
								Sign In
							{/if}
						</button>
					</div>
				</form>

				<div class="mt-8 text-center">
					<p class="text-xs text-gray-600">Restricted Access.</p>
				</div>
			</div>
		</div>
	{/if}
</div>
