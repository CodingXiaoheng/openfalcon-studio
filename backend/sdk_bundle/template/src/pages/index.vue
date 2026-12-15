<template>
  <div class="root">
    <text class="title">OpenFalcon Wish Ready</text>
  </div>
</template>

<script lang="ts">
import { definePage } from "@openfalcon/sdk";
export default definePage({
  data() {
    return {};
  },
});
</script>

<style>
.root {
  flex: 1;
  background-color: #000000;
  justify-content: center;
  align-items: center;
}
.title {
  color: #ffffff;
  font-size: 24spx;
}
</style>
