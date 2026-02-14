<template>
  <div class="screenshot-viewer">
    <div v-for="(item, i) in list" :key="i" class="thumb">
      <el-image
        :src="item.url"
        :preview-src-list="list.map((x) => x.url)"
        :initial-index="i"
        fit="contain"
        style="width: 160px; height: 120px; cursor: pointer"
      />
      <span>步骤 {{ item.seq }}</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  list: {
    type: Array,
    default: () => [],
  },
})
</script>

<style scoped>
.screenshot-viewer {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}
.thumb {
  display: flex;
  flex-direction: column;
  align-items: center;
}
.thumb span {
  font-size: 12px;
  margin-top: 4px;
}
</style>
