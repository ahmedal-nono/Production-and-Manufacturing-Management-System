<template>
  <div>
    <Popup
      :embedded="embedded"
      :visible="showBOMsPopup"
      @update:visible="(value: boolean) => emitEvent('update:showBOMsPopup', value)"
    >
      <!-- Toolbar -->
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div class="relative w-full sm:max-w-sm">
            <label for="bom-search" class="sr-only">{{ t('boms.searchLabel') }}</label>
            <Search
              class="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-fg-subtle"
              aria-hidden="true"
            />
            <input
              id="bom-search"
              v-model="searchQuery"
              type="search"
              :placeholder="t('boms.searchPlaceholder')"
              :class="searchControlClasses"
            />
          </div>

          <div class="w-full sm:w-44">
            <label for="bom-status-filter" class="sr-only">{{ t('boms.filterStatus') }}</label>
            <select id="bom-status-filter" v-model="statusFilter" :class="controlClasses">
              <option value="all">{{ t('common.allStatuses') }}</option>
              <option value="Draft">{{ enumLabel('bomStatus', 'Draft') }}</option>
              <option value="Approved">{{ enumLabel('bomStatus', 'Approved') }}</option>
            </select>
          </div>
        </div>

        <Button v-if="canManage" class="w-full shrink-0 sm:w-auto" @click="createBOM">
          <template #icon><Plus class="size-4" aria-hidden="true" /></template>
          {{ t('boms.new') }}
        </Button>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p class="text-xs text-fg-subtle" aria-live="polite">
          <template v-if="bomsLoading">{{ t('boms.loading') }}</template>
          <template v-else>
            {{ t('boms.showing', { shown: filteredBOMs.length, total: boms.length }, boms.length) }}
          </template>
        </p>

        <Button v-if="hasActiveFilters" variant="ghost" size="sm" @click="clearFilters">
          <template #icon><X class="size-4" aria-hidden="true" /></template>
          {{ t('boms.clearFilters') }}
        </Button>
      </div>

      <div
        v-if="listError"
        role="alert"
        class="mt-3 flex flex-col gap-2 rounded-card border border-danger/30 bg-danger-soft p-3 text-sm text-danger sm:flex-row sm:items-center sm:justify-between"
      >
        <p class="flex items-start gap-2">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{{ listError }}</span>
        </p>
        <Button variant="secondary" size="sm" @click="fetchBOMs">{{ t('boms.retry') }}</Button>
      </div>

      <!-- Desktop table -->
      <div class="mt-3 hidden overflow-x-auto rounded-card border border-line md:block">
        <table class="w-full text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('boms.columns.bom') }}</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold lg:table-cell">
                {{ t('boms.columns.productCode') }}
              </th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold xl:table-cell">
                {{ t('boms.columns.components') }}
              </th>
              <th scope="col" class="px-3 py-2.5 font-semibold">{{ t('boms.columns.status') }}</th>
              <th scope="col" class="hidden px-3 py-2.5 font-semibold min-[1440px]:table-cell">
                {{ t('boms.columns.updated') }}
              </th>
              <th
                v-if="canManage"
                scope="col"
                class="px-2 py-2.5 text-end font-semibold xl:px-3"
              >
                {{ t('boms.columns.actions') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <SkeletonRows v-if="bomsLoading" :rows="4" :cols="4" />
            <tr v-else-if="filteredBOMs.length === 0">
              <td :colspan="canManage ? 6 : 5">
                <EmptyState
                  :icon="Boxes"
                  :title="hasActiveFilters ? t('boms.emptyMatchTitle') : t('boms.emptyTitle')"
                  :description="
                    hasActiveFilters ? t('boms.emptyMatchHint') : t('boms.emptyHint')
                  "
                >
                  <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
                    {{ t('boms.clearFilters') }}
                  </Button>
                  <Button v-else-if="canManage" size="sm" @click="createBOM">
                    {{ t('boms.new') }}
                  </Button>
                </EmptyState>
              </td>
            </tr>
            <template v-else>
              <tr
                v-for="bom in filteredBOMs"
                :key="bom.id"
                class="transition-colors hover:bg-surface-muted/60"
              >
                <td class="px-3 py-3">
                  <p class="font-medium text-fg">
                    <LocalizedText :en="bom.name" :ar="bom.name_ar" />
                  </p>
                  <p class="mt-0.5 truncate text-xs text-fg-subtle">
                    {{ t('boms.version', { version: bom.version }) }}
                    <span class="lg:hidden"> · {{ bom.product_code }}</span>
                  </p>
                </td>
                <td class="hidden px-3 py-3 font-mono text-xs whitespace-nowrap text-fg-muted lg:table-cell">
                  {{ bom.product_code }}
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted xl:table-cell">
                  {{ bom.components?.length ?? 0 }}
                </td>
                <td class="px-3 py-3">
                  <Badge :tone="statusTone(bom.status)" dot>{{ enumLabel('bomStatus', bom.status) }}</Badge>
                </td>
                <td class="hidden px-3 py-3 whitespace-nowrap text-fg-muted min-[1440px]:table-cell">
                  {{ formatDate(bom.last_updated) }}
                </td>
                <td v-if="canManage" class="px-2 py-3 xl:px-3">
                  <div class="flex items-center justify-end gap-1">
                    <IconButton :label="t('boms.view')" size="sm" @click="viewBOM(bom.id)">
                      <Eye class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton :label="t('boms.edit')" size="sm" @click="editBOM(bom.id)">
                      <Pencil class="size-4" aria-hidden="true" />
                    </IconButton>
                    <IconButton
                      :label="t('boms.delete')"
                      size="sm"
                      class="text-danger hover:bg-danger-soft hover:text-danger"
                      @click="deleteBOM(bom)"
                    >
                      <Trash2 class="size-4" aria-hidden="true" />
                    </IconButton>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- Mobile cards -->
      <div class="mt-3 md:hidden">
        <div v-if="bomsLoading" class="grid gap-3" aria-hidden="true">
          <div
            v-for="n in 3"
            :key="n"
            class="animate-pulse rounded-card border border-line bg-surface p-4"
          >
            <div class="h-4 w-1/2 rounded bg-surface-muted" />
            <div class="mt-2 h-3 w-1/3 rounded bg-surface-muted" />
            <div class="mt-4 h-3 w-2/3 rounded bg-surface-muted" />
          </div>
        </div>

        <EmptyState
          v-else-if="filteredBOMs.length === 0"
          :icon="Boxes"
          :title="hasActiveFilters ? t('boms.emptyMatchTitle') : t('boms.emptyTitle')"
          :description="hasActiveFilters ? t('boms.emptyMatchHint') : t('boms.emptyHint')"
        >
          <Button v-if="hasActiveFilters" variant="secondary" size="sm" @click="clearFilters">
            {{ t('boms.clearFilters') }}
          </Button>
          <Button v-else-if="canManage" size="sm" @click="createBOM">{{ t('boms.new') }}</Button>
        </EmptyState>

        <ul v-else class="grid gap-3">
          <li
            v-for="bom in filteredBOMs"
            :key="bom.id"
            class="rounded-card border border-line bg-surface p-4"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-fg">
                  <LocalizedText :en="bom.name" :ar="bom.name_ar" />
                </p>
                <p class="mt-0.5 truncate font-mono text-xs text-fg-subtle">
                  {{ bom.product_code }} · {{ bom.version }}
                </p>
              </div>
              <Badge :tone="statusTone(bom.status)" dot>
                {{ enumLabel('bomStatus', bom.status) }}
              </Badge>
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt class="text-fg-subtle">{{ t('boms.columns.components') }}</dt>
                <dd class="mt-0.5 font-medium text-fg">{{ bom.components?.length ?? 0 }}</dd>
              </div>
              <div>
                <dt class="text-fg-subtle">{{ t('boms.columns.updated') }}</dt>
                <dd class="mt-0.5 truncate font-medium text-fg">
                  {{ formatDate(bom.last_updated) }}
                </dd>
              </div>
            </dl>

            <div v-if="canManage" class="mt-3 grid grid-cols-3 gap-2">
              <Button variant="secondary" size="sm" @click="viewBOM(bom.id)">
                {{ t('actions.view') }}
              </Button>
              <Button variant="secondary" size="sm" @click="editBOM(bom.id)">
                {{ t('actions.edit') }}
              </Button>
              <Button variant="danger" size="sm" @click="deleteBOM(bom)">
                {{ t('actions.delete') }}
              </Button>
            </div>
          </li>
        </ul>
      </div>
    </Popup>

    <!-- Create / edit dialog -->
    <Popup
      :title="isEditing ? t('boms.editTitle') : t('boms.createTitle')"
      size="xl"
      :visible="showFormPopup"
      @update:visible="closeForm"
    >
      <form id="bom-form" class="space-y-5" novalidate @submit.prevent="saveBOM">
        <div class="grid gap-4 sm:grid-cols-2">
          <div class="min-w-0">
            <Field :label="t('boms.fields.name')" html-for="bom-name" required :error="errors.name">
              <input
                id="bom-name"
                v-model="bomForm.bomName"
                type="text"
                maxlength="255"
                dir="ltr"
                :placeholder="t('boms.placeholders.name')"
                :class="controlClasses"
              />
            </Field>
            <label for="bom-name-ar" class="mt-2 mb-1 block text-xs font-medium text-fg-subtle">
              {{ t('boms.fields.nameAr') }}
            </label>
            <input
              id="bom-name-ar"
              v-model="bomForm.bomNameAr"
              type="text"
              maxlength="255"
              dir="rtl"
              lang="ar"
              :placeholder="t('boms.placeholders.nameAr')"
              :class="controlClasses"
            />
          </div>

          <template v-if="isEditing">
            <Field
              :label="t('boms.fields.productCode')"
              html-for="bom-product-code"
              required
              :error="errors.product_code"
            >
              <input
                id="bom-product-code"
                v-model="bomForm.productCode"
                type="text"
                maxlength="50"
                :class="controlClasses"
              />
            </Field>
          </template>
          <Field
            v-else
            :label="t('boms.fields.product')"
            html-for="bom-product-code"
            required
            :error="errors.product_code"
            :hint="
              productsLoading
                ? t('boms.hints.loadingProducts')
                : products.length
                  ? undefined
                  : t('boms.hints.noProducts')
            "
          >
            <select
              id="bom-product-code"
              v-model="bomForm.productCode"
              :class="controlClasses"
              :disabled="productsLoading || products.length === 0"
            >
              <option value="" disabled>{{ t('boms.placeholders.product') }}</option>
              <option v-for="product in products" :key="product.id" :value="product.sku">
                {{ pickLocalized(product.name, product.name_ar) }} ({{ product.sku }})
              </option>
            </select>
          </Field>

          <Field :label="t('boms.fields.status')" html-for="bom-status" :error="errors.status">
            <select id="bom-status" v-model="bomForm.status" :class="controlClasses">
              <option value="Draft">{{ enumLabel('bomStatus', 'Draft') }}</option>
              <option value="Approved">{{ enumLabel('bomStatus', 'Approved') }}</option>
            </select>
          </Field>
        </div>

        <div
          class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-card border border-line bg-surface-muted/60 px-3 py-2 text-xs text-fg-muted"
        >
          <Boxes class="size-4 shrink-0 text-fg-subtle" aria-hidden="true" />
          <span>
            {{ t('boms.summary.version') }}
            <span class="font-mono text-fg">{{ isEditing ? bomForm.version : nextVersion }}</span>
          </span>
          <span aria-hidden="true">·</span>
          <span>
            {{
              t('boms.summary.components', { count: bomForm.components.length }, bomForm.components.length)
            }}
          </span>
          <span class="ms-auto font-semibold text-fg">{{ formatCurrency(totalCost) }}</span>
        </div>

        <section>
          <div class="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h3 class="text-sm font-semibold text-fg">
                {{ t('boms.componentsSection.title') }}
              </h3>
              <p class="mt-0.5 text-xs text-fg-subtle">
                {{ t('boms.componentsSection.hint') }}
              </p>
            </div>
            <Button
              v-if="bomForm.components.length"
              type="button"
              variant="secondary"
              size="sm"
              @click="addComponent"
            >
              <template #icon><Plus class="size-4" aria-hidden="true" /></template>
              {{ t('boms.componentsSection.add') }}
            </Button>
          </div>

          <p
            v-if="errors.components"
            role="alert"
            class="mt-3 rounded-control border border-danger/30 bg-danger-soft px-3 py-2 text-sm text-danger"
          >
            {{ errors.components }}
          </p>

          <div v-if="bomForm.components.length === 0" class="mt-3">
            <EmptyState
              :icon="Boxes"
              :title="t('boms.componentsSection.emptyTitle')"
              :description="t('boms.componentsSection.emptyHint')"
            >
              <Button variant="secondary" size="sm" @click="addComponent">
                {{ t('boms.componentsSection.add') }}
              </Button>
            </EmptyState>
          </div>

          <!-- Desktop editor -->
          <div
            v-else
            class="mt-3 hidden overflow-hidden rounded-card border border-line md:block"
          >
            <table class="w-full table-fixed text-start text-sm">
              <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
                <tr>
                  <th scope="col" class="px-2 py-2 font-semibold">{{ t('boms.fields.componentName') }}</th>
                  <th scope="col" class="hidden w-36 px-2 py-2 font-semibold lg:table-cell">
                    {{ t('boms.fields.partNumber') }}
                  </th>
                  <th scope="col" class="hidden w-40 px-2 py-2 font-semibold xl:table-cell">
                    {{ t('boms.componentsSection.material') }}
                  </th>
                  <th scope="col" class="w-20 px-2 py-2 font-semibold">{{ t('boms.componentsSection.qty') }}</th>
                  <th scope="col" class="w-24 px-2 py-2 font-semibold">{{ t('boms.fields.unit') }}</th>
                  <th scope="col" class="w-32 px-2 py-2 font-semibold">{{ t('boms.fields.unitCost') }}</th>
                  <th scope="col" class="w-24 px-2 py-2 text-end font-semibold">{{ t('boms.componentsSection.total') }}</th>
                  <th scope="col" class="w-12 px-2 py-2"><span class="sr-only">{{ t('actions.remove') }}</span></th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr v-for="(component, index) in bomForm.components" :key="index">
                  <td class="px-2 py-2 align-top">
                    <label :for="`bom-component-name-${index}`" class="sr-only">
                      {{ t('boms.fields.componentName') }}
                    </label>
                    <input
                      :id="`bom-component-name-${index}`"
                      v-model="component.name"
                      type="text"
                      maxlength="255"
                      :placeholder="t('boms.placeholders.componentName')"
                      :class="controlClasses"
                      :aria-invalid="compError(index, 'name') ? true : undefined"
                    />
                    <input
                      :id="`bom-component-name-ar-${index}`"
                      v-model="component.nameAr"
                      type="text"
                      maxlength="255"
                      dir="rtl"
                      lang="ar"
                      :aria-label="t('boms.placeholders.nameAr')"
                      :placeholder="t('boms.placeholders.nameAr')"
                      :class="[controlClasses, 'mt-1.5']"
                    />
                    <p v-if="compError(index, 'name')" class="mt-1 text-xs text-danger">
                      {{ compError(index, 'name') }}
                    </p>

                    <div class="mt-2 lg:hidden">
                      <label :for="`bom-component-part-${index}`" class="sr-only">
                        {{ t('boms.fields.partNumber') }}
                      </label>
                      <input
                        :id="`bom-component-part-${index}`"
                        v-model="component.partNumber"
                        type="text"
                        maxlength="50"
                        :placeholder="t('boms.placeholders.partNumber')"
                        :class="controlClasses"
                        :aria-invalid="compError(index, 'part_number') ? true : undefined"
                      />
                      <p
                        v-if="compError(index, 'part_number')"
                        class="mt-1 text-xs text-danger"
                      >
                        {{ compError(index, 'part_number') }}
                      </p>
                    </div>

                    <div class="mt-2 xl:hidden">
                      <label :for="`bom-component-material-${index}`" class="sr-only">
                        {{ t('boms.componentsSection.material') }}
                      </label>
                      <select
                        :id="`bom-component-material-${index}`"
                        v-model="component.material"
                        :class="controlClasses"
                        :disabled="materialsLoading"
                        @change="onMaterialChange(component)"
                      >
                        <option :value="null">{{ t('boms.componentsSection.noMaterial') }}</option>
                        <option
                          v-for="material in materials"
                          :key="material.id"
                          :value="material.id"
                        >
                          {{ material.code }} ·
                          {{ pickLocalized(material.name, material.name_ar) }}
                          {{ material.is_active ? '' : t('boms.componentsSection.inactive') }}
                        </option>
                      </select>
                    </div>
                  </td>

                  <td class="hidden px-2 py-2 align-top lg:table-cell">
                    <label :for="`bom-component-part-lg-${index}`" class="sr-only">
                      {{ t('boms.fields.partNumber') }}
                    </label>
                    <input
                      :id="`bom-component-part-lg-${index}`"
                      v-model="component.partNumber"
                      type="text"
                      maxlength="50"
                      :placeholder="t('boms.placeholders.partNo')"
                      :class="controlClasses"
                      :aria-invalid="compError(index, 'part_number') ? true : undefined"
                    />
                    <p v-if="compError(index, 'part_number')" class="mt-1 text-xs text-danger">
                      {{ compError(index, 'part_number') }}
                    </p>
                  </td>

                  <td class="hidden px-2 py-2 align-top xl:table-cell">
                    <label :for="`bom-component-material-lg-${index}`" class="sr-only">
                      {{ t('boms.componentsSection.material') }}
                    </label>
                    <select
                      :id="`bom-component-material-lg-${index}`"
                      v-model="component.material"
                      :class="controlClasses"
                      :disabled="materialsLoading"
                      @change="onMaterialChange(component)"
                    >
                      <option :value="null">{{ t('boms.componentsSection.noMaterial') }}</option>
                      <option
                        v-for="material in materials"
                        :key="material.id"
                        :value="material.id"
                      >
                        {{ material.code }} · {{ pickLocalized(material.name, material.name_ar) }}
                        {{ material.is_active ? '' : t('boms.componentsSection.inactive') }}
                      </option>
                    </select>
                  </td>

                  <td class="px-2 py-2 align-top">
                    <label :for="`bom-component-qty-${index}`" class="sr-only">{{ t('boms.fields.quantity') }}</label>
                    <input
                      :id="`bom-component-qty-${index}`"
                      v-model.number="component.quantity"
                      type="number"
                      min="1"
                      step="1"
                      inputmode="numeric"
                      :class="controlClasses"
                      :aria-invalid="compError(index, 'quantity') ? true : undefined"
                    />
                    <p v-if="compError(index, 'quantity')" class="mt-1 text-xs text-danger">
                      {{ compError(index, 'quantity') }}
                    </p>
                  </td>

                  <td class="px-2 py-2 align-top">
                    <label :for="`bom-component-unit-${index}`" class="sr-only">{{ t('boms.fields.unit') }}</label>
                    <select
                      :id="`bom-component-unit-${index}`"
                      v-model="component.unit"
                      :class="controlClasses"
                    >
                      <option v-for="unit in unitOptions(component.unit)" :key="unit" :value="unit">
                        {{ unit }}
                      </option>
                    </select>
                  </td>

                  <td class="px-2 py-2 align-top">
                    <label :for="`bom-component-cost-${index}`" class="sr-only">{{ t('boms.fields.unitCost') }}</label>
                    <input
                      :id="`bom-component-cost-${index}`"
                      v-model.number="component.unitCost"
                      type="number"
                      min="0.01"
                      step="0.01"
                      inputmode="decimal"
                      :class="controlClasses"
                      :aria-invalid="compError(index, 'unit_cost') ? true : undefined"
                    />
                    <p v-if="compError(index, 'unit_cost')" class="mt-1 text-xs text-danger">
                      {{ compError(index, 'unit_cost') }}
                    </p>
                  </td>

                  <td class="px-2 py-2 text-end align-top">
                    <p class="py-3 text-sm font-medium text-fg tabular-nums">
                      {{ formatCurrency(lineTotal(component)) }}
                    </p>
                  </td>

                  <td class="px-2 py-2 align-top">
                    <div class="flex justify-end pt-1">
                      <IconButton
                        :label="t('boms.componentsSection.remove', { index: index + 1 })"
                        size="sm"
                        class="text-danger hover:bg-danger-soft hover:text-danger"
                        @click="removeComponent(index)"
                      >
                        <Trash2 class="size-4" aria-hidden="true" />
                      </IconButton>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile editor -->
          <ul v-if="bomForm.components.length" class="mt-3 grid gap-3 md:hidden">
            <li
              v-for="(component, index) in bomForm.components"
              :key="index"
              class="rounded-card border border-line bg-surface-muted/40 p-3"
            >
              <div class="flex items-center justify-between gap-2">
                <p class="text-xs font-semibold tracking-wide text-fg-muted uppercase">
                  {{ t('boms.componentsSection.item', { index: index + 1 }) }}
                </p>
                <IconButton
                  :label="t('boms.componentsSection.remove', { index: index + 1 })"
                  size="sm"
                  class="text-danger hover:bg-danger-soft hover:text-danger"
                  @click="removeComponent(index)"
                >
                  <Trash2 class="size-4" aria-hidden="true" />
                </IconButton>
              </div>

              <div class="mt-2 grid grid-cols-2 gap-3">
                <div class="col-span-2 grid gap-2 sm:grid-cols-2">
                  <Field
                    :label="t('boms.fields.componentName')"
                    :html-for="`bom-m-name-${index}`"
                    :error="compError(index, 'name')"
                  >
                    <input
                      :id="`bom-m-name-${index}`"
                      v-model="component.name"
                      type="text"
                      maxlength="255"
                      dir="ltr"
                      :placeholder="t('boms.placeholders.componentName')"
                      :class="controlClasses"
                    />
                  </Field>
                  <Field :label="t('boms.fields.nameAr')" :html-for="`bom-m-name-ar-${index}`">
                    <input
                      :id="`bom-m-name-ar-${index}`"
                      v-model="component.nameAr"
                      type="text"
                      maxlength="255"
                      dir="rtl"
                      lang="ar"
                      :placeholder="t('boms.placeholders.nameAr')"
                      :class="controlClasses"
                    />
                  </Field>
                </div>

                <Field
                  class="col-span-2"
                  :label="t('boms.fields.partNumber')"
                  :html-for="`bom-m-part-${index}`"
                  :error="compError(index, 'part_number')"
                >
                  <input
                    :id="`bom-m-part-${index}`"
                    v-model="component.partNumber"
                    type="text"
                    maxlength="50"
                    :placeholder="t('boms.placeholders.partNumber')"
                    :class="controlClasses"
                  />
                </Field>

                <Field
                  class="col-span-2"
                  :label="t('boms.componentsSection.material')"
                  :html-for="`bom-m-material-${index}`"
                >
                  <select
                    :id="`bom-m-material-${index}`"
                    v-model="component.material"
                    :class="controlClasses"
                    :disabled="materialsLoading"
                    @change="onMaterialChange(component)"
                  >
                    <option :value="null">{{ t('boms.componentsSection.noMaterial') }}</option>
                    <option
                      v-for="material in materials"
                      :key="material.id"
                      :value="material.id"
                    >
                      {{ material.code }} · {{ pickLocalized(material.name, material.name_ar) }}
                      {{ material.is_active ? '' : t('boms.componentsSection.inactive') }}
                    </option>
                  </select>
                  <p class="mt-1 text-xs text-fg-subtle">
                    {{ t('boms.componentsSection.materialHint') }}
                  </p>
                </Field>

                <Field
                  :label="t('boms.fields.quantity')"
                  :html-for="`bom-m-qty-${index}`"
                  :error="compError(index, 'quantity')"
                >
                  <input
                    :id="`bom-m-qty-${index}`"
                    v-model.number="component.quantity"
                    type="number"
                    min="1"
                    step="1"
                    inputmode="numeric"
                    :class="controlClasses"
                  />
                </Field>

                <Field :label="t('boms.fields.unit')" :html-for="`bom-m-unit-${index}`">
                  <select
                    :id="`bom-m-unit-${index}`"
                    v-model="component.unit"
                    :class="controlClasses"
                  >
                    <option v-for="unit in unitOptions(component.unit)" :key="unit" :value="unit">
                      {{ unit }}
                    </option>
                  </select>
                </Field>

                <Field
                  :label="t('boms.fields.unitCost')"
                  :html-for="`bom-m-cost-${index}`"
                  :error="compError(index, 'unit_cost')"
                >
                  <input
                    :id="`bom-m-cost-${index}`"
                    v-model.number="component.unitCost"
                    type="number"
                    min="0.01"
                    step="0.01"
                    inputmode="decimal"
                    :class="controlClasses"
                  />
                </Field>

                <div>
                  <p class="mb-1.5 block text-sm font-medium text-fg">
                    {{ t('boms.componentsSection.lineTotal') }}
                  </p>
                  <p class="flex h-11 items-center text-sm font-semibold text-fg tabular-nums">
                    {{ formatCurrency(lineTotal(component)) }}
                  </p>
                </div>
              </div>
            </li>
          </ul>
        </section>

        <div
          class="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-4 text-sm"
        >
          <span class="text-fg-muted">{{ t('boms.componentsSection.estimatedTotal') }}</span>
          <span class="text-base font-semibold text-fg tabular-nums">
            {{ formatCurrency(totalCost) }}
          </span>
        </div>
      </form>

      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" :disabled="saving" @click="closeForm">{{ t('actions.cancel') }}</Button>
          <Button type="submit" form="bom-form" :loading="saving">
            {{ isEditing ? t('boms.saveChanges') : t('boms.save') }}
          </Button>
        </div>
      </template>
    </Popup>

    <!-- Read-only dialog -->
    <Popup
      :title="t('boms.detailsTitle')"
      size="lg"
      :visible="showViewBOMsPopup"
      @update:visible="showViewBOMsPopup = $event"
    >
      <div class="rounded-card border border-line bg-surface-muted/60 p-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="truncate text-base font-semibold text-fg">
              <LocalizedText :en="bomForm.bomName" :ar="bomForm.bomNameAr" />
            </p>
            <p class="mt-1 font-mono text-xs text-fg-subtle">
              {{ bomForm.productCode }} · {{ t('boms.version', { version: bomForm.version }) }}
            </p>
          </div>
          <Badge :tone="statusTone(bomForm.status)" dot>
            {{ enumLabel('bomStatus', bomForm.status) }}
          </Badge>
        </div>
      </div>

      <dl class="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
        <div>
          <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
            {{ t('boms.estimates.components') }}
          </dt>
          <dd class="mt-1 text-sm text-fg">{{ bomForm.components.length }}</dd>
        </div>
        <div>
          <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
            {{ t('boms.estimates.estimatedCost') }}
          </dt>
          <dd class="mt-1 text-sm font-semibold text-fg tabular-nums">
            {{ formatCurrency(totalCost) }}
          </dd>
        </div>
        <div class="col-span-2 sm:col-span-1">
          <dt class="text-xs font-medium tracking-wide text-fg-subtle uppercase">
            {{ t('boms.estimates.lastUpdated') }}
          </dt>
          <dd class="mt-1 text-sm text-fg">{{ formatDate(bomForm.lastUpdated) }}</dd>
        </div>
      </dl>

      <div class="mt-4 hidden overflow-hidden rounded-card border border-line md:block">
        <table class="w-full table-fixed text-start text-sm">
          <thead class="bg-surface-muted text-xs tracking-wide text-fg-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2 font-semibold">{{ t('boms.fields.componentName') }}</th>
              <th scope="col" class="hidden w-40 px-3 py-2 font-semibold lg:table-cell">
                {{ t('boms.fields.partNumber') }}
              </th>
              <th scope="col" class="hidden w-40 px-3 py-2 font-semibold lg:table-cell">
                {{ t('boms.componentsSection.material') }}
              </th>
              <th scope="col" class="w-16 px-3 py-2 text-end font-semibold">
                {{ t('boms.componentsSection.qty') }}
              </th>
              <th scope="col" class="w-16 px-3 py-2 font-semibold">{{ t('boms.fields.unit') }}</th>
              <th scope="col" class="w-24 px-3 py-2 text-end font-semibold">
                {{ t('boms.fields.unitCost') }}
              </th>
              <th scope="col" class="w-24 px-3 py-2 text-end font-semibold">
                {{ t('boms.componentsSection.total') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <tr v-if="bomForm.components.length === 0">
              <td colspan="7" class="px-3 py-6 text-center text-sm text-fg-subtle">
                {{ t('boms.noComponents') }}
              </td>
            </tr>
            <tr v-for="(component, index) in bomForm.components" :key="index">
              <td class="px-3 py-2.5">
                <p class="font-medium text-fg">
                  <LocalizedText :en="component.name" :ar="component.nameAr" />
                </p>
                <p class="mt-0.5 truncate font-mono text-xs text-fg-subtle lg:hidden">
                  {{ component.partNumber }}
                </p>
                <p class="mt-0.5 truncate text-xs text-fg-subtle lg:hidden">
                  {{ materialLabel(component.material) }}
                </p>
              </td>
              <td class="hidden px-3 py-2.5 font-mono text-xs text-fg-muted lg:table-cell">
                {{ component.partNumber }}
              </td>
              <td class="hidden px-3 py-2.5 text-xs text-fg-muted lg:table-cell">
                {{ materialLabel(component.material) }}
              </td>
              <td class="px-3 py-2.5 text-end text-fg-muted tabular-nums">
                {{ component.quantity }}
              </td>
              <td class="px-3 py-2.5 text-fg-muted">{{ component.unit }}</td>
              <td class="px-3 py-2.5 text-end text-fg-muted tabular-nums">
                {{ formatCurrency(Number(component.unitCost) || 0) }}
              </td>
              <td class="px-3 py-2.5 text-end font-medium text-fg tabular-nums">
                {{ formatCurrency(lineTotal(component)) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <ul v-if="bomForm.components.length" class="mt-4 grid gap-3 md:hidden">
        <li
          v-for="(component, index) in bomForm.components"
          :key="index"
          class="rounded-card border border-line bg-surface p-3"
        >
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <p class="truncate text-sm font-medium text-fg">
                <LocalizedText :en="component.name" :ar="component.nameAr" />
              </p>
              <p class="mt-0.5 truncate font-mono text-xs text-fg-subtle">
                {{ component.partNumber }}
              </p>
            </div>
            <p class="text-sm font-semibold text-fg tabular-nums">
              {{ formatCurrency(lineTotal(component)) }}
            </p>
          </div>
          <p class="mt-2 text-xs text-fg-muted">
            {{ materialLabel(component.material) }}
          </p>
          <p class="mt-1 text-xs text-fg-muted">
            {{ component.quantity }} {{ component.unit }} ×
            {{ formatCurrency(Number(component.unitCost) || 0) }}
          </p>
        </li>
      </ul>

      <template #footer>
        <div class="flex justify-end">
          <Button variant="secondary" @click="showViewBOMsPopup = false">{{ t('boms.close') }}</Button>
        </div>
      </template>
    </Popup>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'
import { Boxes, CircleAlert, Eye, Pencil, Plus, Search, Trash2, X } from '@lucide/vue'
import Popup from '@/components/popup.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import Field from '@/ui/Field.vue'
import Button from '@/ui/Button.vue'
import Badge from '@/ui/Badge.vue'
import IconButton from '@/ui/IconButton.vue'
import EmptyState from '@/ui/EmptyState.vue'
import LocalizedText from '@/ui/LocalizedText.vue'
import { controlClasses, searchControlClasses } from '@/ui/field'
import { toast } from '@/composables/useToast'
import { confirmAction } from '@/composables/useConfirm'
import { useUserStore } from '@/stores/user'
import { baseApiUrl } from '@/api'
import { enumLabel, pickLocalized } from '@/i18n/helpers'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { date: formatDate, currency: formatCurrency } = useFormatters()

const API_BASE_URL = `${baseApiUrl}/boms/`

type BadgeTone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger' | 'info'

interface BomComponent {
  id?: number
  name: string
  name_ar?: string
  part_number: string
  quantity: number | string
  unit: string
  unit_cost: string
  material: number | null
}

interface BomRow {
  id: number
  name: string
  name_ar?: string
  product_code: string
  version: string
  status: string
  last_updated: string
  components: BomComponent[]
}

interface ProductRow {
  id: number
  name: string
  name_ar?: string
  sku: string
}

interface MaterialRow {
  id: number
  name: string
  name_ar?: string
  code: string
  unit: string
  unit_cost: string
  is_active: boolean
}

interface ComponentDraft {
  id?: number
  name: string
  nameAr: string
  partNumber: string
  quantity: number | string
  unit: string
  unitCost: number | string
  material: number | null
}

interface BomForm {
  id: number | null
  bomName: string
  bomNameAr: string
  productCode: string
  status: string
  version: string
  lastUpdated: string
  components: ComponentDraft[]
}

defineProps<{
  showBOMsPopup: boolean
  embedded?: boolean
}>()

const emitEvent = defineEmits(['update:showBOMsPopup'])

const userStore = useUserStore()
const canManage = computed(() => {
  const raw = userStore.user?.role_key ?? userStore.user?.role ?? ''
  const role = raw.toLowerCase().replace(/\s+/g, '_')
  return role === 'admin' || role === 'production_manager'
})

const boms = ref<BomRow[]>([])
const bomsLoading = ref(false)
const listError = ref('')
const products = ref<ProductRow[]>([])
const productsLoading = ref(false)
const materials = ref<MaterialRow[]>([])
const materialsLoading = ref(false)

const searchQuery = ref('')
const statusFilter = ref('all')

const showFormPopup = ref(false)
const showViewBOMsPopup = ref(false)
const saving = ref(false)
const errors = ref<Record<string, string>>({})
const compErrors = ref<Record<string, string>>({})

const emptyForm = (): BomForm => ({
  id: null,
  bomName: '',
  bomNameAr: '',
  productCode: '',
  status: 'Draft',
  version: '',
  lastUpdated: '',
  components: [],
})

const bomForm = ref<BomForm>(emptyForm())

const isEditing = computed(() => bomForm.value.id !== null)
const hasActiveFilters = computed(
  () => searchQuery.value.trim() !== '' || statusFilter.value !== 'all',
)

const filteredBOMs = computed(() =>
  boms.value.filter((bom) => {
    const query = searchQuery.value.trim().toLowerCase()
    const matchesSearch =
      query === '' ||
      (bom.name ?? '').toLowerCase().includes(query) ||
      (bom.name_ar ?? '').toLowerCase().includes(query) ||
      (bom.product_code ?? '').toLowerCase().includes(query)
    const matchesStatus = statusFilter.value === 'all' || bom.status === statusFilter.value
    return matchesSearch && matchesStatus
  }),
)

const lineTotal = (component: ComponentDraft | BomComponent) => {
  const quantity = component.quantity
  const cost = 'unitCost' in component ? component.unitCost : component.unit_cost
  return (Number(quantity) || 0) * (Number(cost) || 0)
}

const totalCost = computed(() =>
  bomForm.value.components.reduce((total, component) => total + lineTotal(component), 0),
)

const statusTone = (status: string): BadgeTone => {
  const value = (status || '').toLowerCase()
  if (value.includes('approv') || value.includes('active') || value.includes('releas')) {
    return 'success'
  }
  if (value.includes('draft') || value.includes('pending') || value.includes('review')) {
    return 'warning'
  }
  return 'neutral'
}

const nextVersion = computed(() => generateNewVersion(bomForm.value.version))

function generateNewVersion(currentVersion: string) {
  const base = currentVersion || 'v1.0'
  const number = Number.parseFloat(base.slice(1)) || 1.0
  return `v${(number + 0.1).toFixed(1)}`
}

const compError = (index: number, field: string) => compErrors.value[`${index}-${field}`]

const fetchBOMs = async () => {
  bomsLoading.value = true
  listError.value = ''
  try {
    const { data } = await axios.get(API_BASE_URL)
    boms.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching BOMs:', error)
    listError.value = t('boms.loadFailed')
  } finally {
    bomsLoading.value = false
  }
}

const fetchProducts = async () => {
  productsLoading.value = true
  try {
    const { data } = await axios.get(`${baseApiUrl}/products/`)
    products.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching products:', error)
  } finally {
    productsLoading.value = false
  }
}

const fetchMaterials = async () => {
  materialsLoading.value = true
  try {
    const { data } = await axios.get(`${baseApiUrl}/inventory/materials/`)
    materials.value = Array.isArray(data) ? data : (data?.results ?? [])
  } catch (error) {
    console.error('Error fetching materials:', error)
  } finally {
    materialsLoading.value = false
  }
}

const unitOptions = (current: string) => {
  const base = ['pc', 'pcs', 'kg', 'm', 'l']
  return base.includes(current) || !current ? base : [current, ...base]
}

const materialLabel = (materialId: number | null) => {
  if (materialId === null) return t('boms.componentsSection.noMaterial')
  const material = materials.value.find((entry) => entry.id === materialId)
  if (!material) return t('boms.componentsSection.noMaterial')
  return `${material.code} · ${pickLocalized(material.name, material.name_ar)}`
}

const onMaterialChange = (component: ComponentDraft) => {
  const material = materials.value.find((entry) => entry.id === component.material)
  if (!material) return
  if (!component.name.trim()) component.name = material.name
  if (!component.nameAr.trim()) component.nameAr = material.name_ar ?? ''
  if (!component.partNumber.trim()) component.partNumber = material.code
  component.unit = material.unit
  const cost = Number.parseFloat(String(material.unit_cost))
  if (!Number(component.unitCost) && Number.isFinite(cost)) component.unitCost = cost
}

const fetchBOMById = async (id: number): Promise<BomRow | null> => {
  try {
    const { data } = await axios.get(`${API_BASE_URL}${id}/`)
    return data as BomRow
  } catch (error) {
    console.error(`Error fetching BOM ${id}:`, error)
    toast.error(t('boms.loadOneFailed'), t('boms.retryHint'))
    return null
  }
}

const toForm = (bom: BomRow): BomForm => ({
  id: bom.id,
  bomName: bom.name,
  bomNameAr: bom.name_ar ?? '',
  productCode: bom.product_code,
  status: bom.status,
  version: bom.version || 'v1.0',
  lastUpdated: bom.last_updated,
  components: (bom.components ?? []).map((component) => {
    const cost = Number.parseFloat(String(component.unit_cost))
    return {
      id: component.id,
      name: component.name,
      nameAr: component.name_ar ?? '',
      partNumber: component.part_number,
      quantity: component.quantity,
      unit: component.unit,
      unitCost: Number.isFinite(cost) ? cost : 0,
      material: component.material ?? null,
    }
  }),
})

const resetForm = () => {
  bomForm.value = emptyForm()
  errors.value = {}
  compErrors.value = {}
}

const clearFilters = () => {
  searchQuery.value = ''
  statusFilter.value = 'all'
}

const createBOM = () => {
  resetForm()
  showFormPopup.value = true
}

const closeForm = () => {
  showFormPopup.value = false
  errors.value = {}
  compErrors.value = {}
}

const editBOM = async (id: number) => {
  const bom = await fetchBOMById(id)
  if (!bom) return
  bomForm.value = toForm(bom)
  errors.value = {}
  compErrors.value = {}
  showFormPopup.value = true
}

const viewBOM = async (id: number) => {
  const bom = await fetchBOMById(id)
  if (!bom) return
  bomForm.value = toForm(bom)
  showViewBOMsPopup.value = true
}

const addComponent = () => {
  bomForm.value.components.push({
    name: '',
    nameAr: '',
    partNumber: '',
    quantity: 1,
    unit: 'pc',
    unitCost: 0,
    material: null,
  })
}

const removeComponent = (index: number) => {
  bomForm.value.components.splice(index, 1)
  compErrors.value = {}
}

const validate = (): boolean => {
  errors.value = {}
  compErrors.value = {}
  let isValid = true

  if (!bomForm.value.bomName.trim()) {
    errors.value.name = t('boms.errors.nameRequired')
    isValid = false
  }

  if (!bomForm.value.productCode.trim()) {
    errors.value.product_code = isEditing.value
      ? t('boms.errors.productCodeRequired')
      : t('boms.errors.selectProduct')
    isValid = false
  }

  if (bomForm.value.components.length === 0) {
    errors.value.components = t('boms.errors.noComponents')
    isValid = false
  }

  bomForm.value.components.forEach((component, index) => {
    if (!component.name.trim()) {
      compErrors.value[`${index}-name`] = t('boms.errors.componentNameRequired')
      isValid = false
    }
    if (!component.partNumber.trim()) {
      compErrors.value[`${index}-part_number`] = t('boms.errors.partNumberRequired')
      isValid = false
    }
    const quantity = Number(component.quantity)
    if (!Number.isFinite(quantity) || quantity < 1) {
      compErrors.value[`${index}-quantity`] = t('boms.errors.minQuantity')
      isValid = false
    }
    const cost = Number(component.unitCost)
    if (!Number.isFinite(cost) || cost < 0.01) {
      compErrors.value[`${index}-unit_cost`] = t('boms.errors.costRequired')
      isValid = false
    }
  })

  if (!isValid) {
    toast.error(t('boms.errors.checkFields'), t('boms.errors.checkFieldsHint'))
  }

  return isValid
}

const saveBOM = async () => {
  if (saving.value || !validate()) return

  const payload = {
    name: bomForm.value.bomName.trim(),
    name_ar: bomForm.value.bomNameAr.trim(),
    product_code: bomForm.value.productCode.trim(),
    status: bomForm.value.status,
    version: bomForm.value.id ? bomForm.value.version || 'v1.0' : generateNewVersion(''),
    components: bomForm.value.components.map((component) => ({
      name: component.name.trim(),
      name_ar: component.nameAr.trim(),
      part_number: component.partNumber.trim(),
      quantity: Number(component.quantity),
      unit: component.unit,
      unit_cost: (Number(component.unitCost) || 0).toFixed(2),
      material: component.material ?? null,
    })),
  }

  saving.value = true
  try {
    if (bomForm.value.id) {
      const { data } = await axios.put(`${API_BASE_URL}${bomForm.value.id}/`, payload)
      const index = boms.value.findIndex((bom) => bom.id === bomForm.value.id)
      if (index !== -1) {
        boms.value[index] = data as BomRow
      }
      toast.success(t('boms.updated'), payload.name)
    } else {
      const { data } = await axios.post(API_BASE_URL, payload)
      boms.value.push(data as BomRow)
      toast.success(t('boms.created'), payload.name)
    }
    closeForm()
  } catch (error: any) {
    console.error('Error saving BOM:', error)
    applyApiErrors(error?.response?.data)
    toast.error(t('boms.saveFailed'), t('validation.fixErrors'))
  } finally {
    saving.value = false
  }
}

const applyApiErrors = (data: unknown) => {
  errors.value = {}
  compErrors.value = {}
  if (!data || typeof data !== 'object') return

  for (const [field, value] of Object.entries(data as Record<string, unknown>)) {
    if (field === 'components' && Array.isArray(value)) {
      value.forEach((entry, index) => {
        if (!entry || typeof entry !== 'object') return
        for (const [key, message] of Object.entries(entry as Record<string, unknown>)) {
          compErrors.value[`${index}-${key}`] = Array.isArray(message)
            ? message.join(' ')
            : String(message)
        }
      })
      continue
    }
    errors.value[field] = Array.isArray(value) ? value.join(' ') : String(value)
  }
}

const deleteBOM = async (bom: BomRow) => {
  const confirmed = await confirmAction({
    title: t('boms.deleteTitle'),
    message: t('boms.deleteMessage', { name: pickLocalized(bom.name, bom.name_ar), code: bom.product_code }),
    confirmLabel: t('boms.deleteConfirm'),
    tone: 'danger',
  })
  if (!confirmed) return

  const index = boms.value.findIndex((row) => row.id === bom.id)
  if (index === -1) return

  const removed = boms.value[index]
  boms.value.splice(index, 1)

  try {
    await axios.delete(`${API_BASE_URL}${bom.id}/`)
    toast.success(t('boms.deleted'), pickLocalized(bom.name, bom.name_ar))
  } catch (error) {
    console.error(`Error deleting BOM ${bom.id}:`, error)
    if (removed) boms.value.splice(index, 0, removed)
    toast.error(t('boms.deleteFailed'), t('boms.deleteRestored'))
  }
}

onMounted(() => {
  fetchBOMs()
  fetchProducts()
  fetchMaterials()
})
</script>
