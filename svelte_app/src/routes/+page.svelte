<script lang="ts">
  // Svelte 5 Runes for state management
  let loggedIn = $state(false);
  let userId = $state("");
  
  interface NodeData {
    ip: string;
    alias: string;
    load: number;
    status: 'Online' | 'Offline' | 'Alert';
  }

  let nodes = $state<NodeData[]>([
    { ip: '10.0.0.1', alias: 'Core-Router-Alpha', load: 45, status: 'Online' },
    { ip: '10.0.0.4', alias: 'Edge-Node-Beta', load: 89, status: 'Alert' },
    { ip: '10.0.5.2', alias: 'Gateway-Gamma', load: 12, status: 'Online' }
  ]);

  function handleAuth(): void {
    if (userId.length > 3) loggedIn = true;
  }
</script>

<main style="background: #0d0d0d; color: #00ff41; min-height: 100vh; padding: 2rem; font-family: 'Courier New', monospace;">
  {#if !loggedIn}
    <section style="border: 1px solid #00ff41; padding: 3rem; width: 400px; margin: 10vh auto; box-shadow: 0 0 15px #00ff41;">
      <h2 style="text-align: center; letter-spacing: 4px;">NADASH::TERMINAL_AUTH</h2>
      <div style="margin-top: 2rem;">
        <label for="uid" style="display: block; margin-bottom: 0.5rem;">ENTER OPERATOR_ID:</label>
        <input 
          id="uid"
          type="text" 
          bind:value={userId} 
          style="width: 100%; background: #000; color: #00ff41; border: 1px solid #00ff41; padding: 0.5rem; outline: none;"
        />
        <button 
          onclick={handleAuth}
          style="width: 100%; margin-top: 2rem; background: #00ff41; color: #000; border: none; padding: 0.75rem; font-weight: bold; cursor: pointer;"
        >
          EXECUTE_INIT
        </button>
      </div>
    </section>
  {:else}
    <header style="border-bottom: 1px solid #00ff41; padding-bottom: 1rem; margin-bottom: 2rem;">
      <h1>TELETRAFFIC_ANOMALY::DASHBOARD</h1>
      <p>OPERATOR: {userId.toUpperCase()} | STATUS: CONNECTED</p>
    </header>

    <div style="display: grid; gap: 1rem;">
      {#each nodes as node}
        <div style="border: 1px solid #333; padding: 1rem; display: flex; justify-content: space-between; align-items: center;">
          <div>
            <span style="color: #888;">ADDR:</span> {node.ip} <br/>
            <span style="color: #888;">ID:</span> {node.alias}
          </div>
          <div style="text-align: right;">
            <span style="color: {node.status === 'Alert' ? '#ff3e00' : '#00ff41'}">[{node.status}]</span> <br/>
            LOAD: {node.load}%
          </div>
        </div>
      {/each}
    </div>
  {/if}
</main>
