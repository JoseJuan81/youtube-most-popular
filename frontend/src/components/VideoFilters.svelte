<script lang="ts">
  import type { DatePreset, VideoDuration, VideoFormat } from '$lib/types';
  import {
    CATEGORY_OPTIONS,
    CHANNEL_SIZE_OPTIONS,
    DURATION_OPTIONS,
    FORMAT_OPTIONS,
    VIEW_MIN_OPTIONS,
  } from '$lib/types';
  import { videosStore as store } from '$stores/videos';

  const DATES: { value: DatePreset; label: string }[] = [
    { value: 'any', label: 'Cualquier fecha' }, { value: 'today', label: 'Hoy' },
    { value: 'week', label: 'Semana' }, { value: 'month', label: 'Mes' },
    { value: 'year', label: 'Año' }, { value: 'custom', label: 'Personalizado' },
  ];
  const cls = 'mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text';

  let channelInput = $state('');
  let channelError = $state('');
  let timer: ReturnType<typeof setTimeout> | null = null;
  const submitChannel = (raw: string) => {
    const v = raw.trim();
    if (!v) { channelError = ''; void store.setChannelId(null); return; }
    if (!/^UC[A-Za-z0-9_-]{22}$/.test(v)) { channelError = 'ID inválido. Formato: UC seguido de 22 caracteres.'; return; }
    channelError = ''; void store.setChannelId(v as never);
  };
  const scheduleChannel = (v: string) => { channelInput = v; if (timer) clearTimeout(timer); timer = setTimeout(() => submitChannel(v), 300); };
</script>

<section class="space-y-4 border-t border-apple-border pt-5">
  <h3 class="text-xs font-semibold uppercase tracking-wide text-apple-text-2">Filtrar resultados</h3>

  <label class="block text-xs text-apple-text-2">Periodo
    <select class={cls} value={store.state.dateFilter.preset}
      onchange={(e) => void store.setDatePreset(e.currentTarget.value as DatePreset, store.state.dateFilter.after, store.state.dateFilter.before)}>
      {#each DATES as o}<option value={o.value}>{o.label}</option>{/each}
    </select>
  </label>

  {#if store.state.dateFilter.preset === 'custom'}
    <div class="grid grid-cols-2 gap-3">
      <label class="block text-xs text-apple-text-2">Desde
        <input type="date" class={cls} value={store.state.dateFilter.after ?? ''}
          onchange={(e) => void store.setDatePreset('custom', e.currentTarget.value, store.state.dateFilter.before)} />
      </label>
      <label class="block text-xs text-apple-text-2">Hasta
        <input type="date" class={cls} value={store.state.dateFilter.before ?? ''}
          onchange={(e) => void store.setDatePreset('custom', store.state.dateFilter.after, e.currentTarget.value)} />
      </label>
    </div>
  {/if}

  <label class="block text-xs text-apple-text-2">Duración
    <select class={cls} value={store.state.videoDuration}
      onchange={(e) => void store.setVideoDuration(e.currentTarget.value as VideoDuration)}>
      {#each DURATION_OPTIONS as o}<option value={o.value}>{o.label}</option>{/each}
    </select>
  </label>

  <label class="block text-xs text-apple-text-2">Formato
    <select class={cls} value={store.state.videoFormat}
      onchange={(e) => void store.setVideoFormat(e.currentTarget.value as VideoFormat)}>
      {#each FORMAT_OPTIONS as o}<option value={o.value}>{o.label}</option>{/each}
    </select>
  </label>

  <label class="block text-xs text-apple-text-2">Categoría
    <select class={cls} value={store.state.categoryId}
      onchange={(e) => void store.setCategory(e.currentTarget.value)}>
      {#each CATEGORY_OPTIONS as o}<option value={o.value}>{o.label}</option>{/each}
    </select>
  </label>

  <label class="block text-xs text-apple-text-2">Vistas mínimas
    <select class={cls} value={String(store.state.viewCountMin ?? '')}
      onchange={(e) => void store.setViewMin(e.currentTarget.value ? Number(e.currentTarget.value) : null)}>
      {#each VIEW_MIN_OPTIONS as o}<option value={o.value}>{o.label}</option>{/each}
    </select>
  </label>

  <label class="block text-xs text-apple-text-2">Tamaño de canal
    <select class={cls} value={store.state.channelSize}
      onchange={(e) => void store.setChannelSize(e.currentTarget.value)}>
      {#each CHANNEL_SIZE_OPTIONS as o}<option value={o.value}>{o.label}</option>{/each}
    </select>
  </label>
  <p class="text-xs text-apple-text-2">Consejo: ordena por <strong>Outlier</strong> y filtra canales pequeños para hallar formatos virales replicables.</p>

  {#if store.state.mode === 'search'}
    <label class="block text-xs text-apple-text-2">ID de canal <span class="font-normal">(avanzado)</span>
      <input class={cls} value={channelInput} placeholder="UC…" oninput={(e) => scheduleChannel(e.currentTarget.value)} />
      {#if channelError}<span class="mt-1 block text-red-600" role="alert">{channelError}</span>{/if}
    </label>
  {/if}
</section>
