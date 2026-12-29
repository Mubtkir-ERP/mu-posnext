<template>
  <Dialog v-model="open" :options="{ title: __('Open POS Shift'), size: 'xl' }">
    <template #body-content>
      <div class="flex flex-col gap-6">
        <!-- Step 1: Select POS Profile -->
        <div v-if="step === 1" class="flex flex-col gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2 text-start">
              {{ __('Select POS Profile') }}
            </label>
            <div v-if="availableShiftsResource.loading" class="text-center py-4">
              <div class="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            </div>
            <div v-else-if="availableProfiles.length > 0" class="grid grid-cols-1 gap-3 max-h-96 overflow-y-auto pe-1">
              <div
                v-for="profile in availableProfiles"
                :key="profile.name"
                @click="selectPosProfile(profile)"
                @dblclick="profile.shift_status === 'open' && enterOrNext()"
                :class="[
                  'p-4 border rounded-lg cursor-pointer transition-all',
                  selectedProfile?.name === profile.name
                    ? 'border-blue-500 bg-blue-50 ring-2 ring-blue-500'
                    : 'border-gray-200 hover:border-blue-300 hover:bg-gray-50'
                ]"
              >
                <div class="flex justify-between items-start gap-3">
                  <div class="text-start min-w-0">
                    <div class="flex items-center gap-2 flex-wrap">
                      <h3 class="font-medium text-gray-900">{{ profile.name }}</h3>
                      <span
                        v-if="profile.shift_status === 'open'"
                        class="inline-flex items-center gap-1 text-xs font-medium px-2 py-0.5 rounded-full bg-green-100 text-green-800"
                      >
                        <span class="w-1.5 h-1.5 rounded-full bg-green-600"></span>
                        {{ __('Open') }}
                      </span>
                      <span
                        v-else-if="profile.shift_status === 'closed'"
                        class="inline-flex items-center text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-700"
                      >
                        {{ __('Closed') }}
                      </span>
                      <span
                        v-else
                        class="inline-flex items-center text-xs font-medium px-2 py-0.5 rounded-full bg-blue-100 text-blue-700"
                      >
                        {{ __('New') }}
                      </span>
                    </div>
                    <p class="text-sm text-gray-500 mt-1">{{ profile.company }}</p>
                    <p
                      v-if="profile.shift_status === 'open' && profile.open_shift"
                      class="text-xs text-green-700 mt-1"
                    >
                      {{ __('Cashier') }}: {{ profile.open_shift.user_full_name || profile.open_shift.user }}
                    </p>
                  </div>
                  <span class="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded shrink-0">
                    {{ profile.currency }}
                  </span>
                </div>
              </div>
            </div>
            <div v-else class="text-center py-8 text-gray-500">
              <p>{{ __('No POS Profiles available. Please contact your administrator.') }}</p>
            </div>
          </div>

          <div v-if="availableShiftsResource.error || switchShiftResource.error" class="rounded-md bg-red-50 p-4">
            <p class="text-sm text-red-800">{{ availableShiftsResource.error || switchShiftResource.error }}</p>
          </div>
        </div>

        <!-- Step 2: Enter Opening Balances -->
        <div v-if="step === 2" class="flex flex-col gap-4">
          <div class="mb-4">
            <div class="flex items-center justify-between">
              <div class="text-start">
                <h3 class="font-medium text-gray-900">{{ selectedProfile?.name }}</h3>
                <p class="text-sm text-gray-500">{{ selectedProfile?.company }}</p>
              </div>
              <Button variant="subtle" @click="step = 1">{{ __('Change Profile') }}</Button>
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-3 text-start">
              {{ __('Opening Balance (Optional)') }}
            </label>

            <div v-if="dialogDataResource.loading" class="text-center py-4">
              <div class="inline-block animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
            </div>

            <div v-else-if="paymentMethods.length > 0" class="flex flex-col gap-3">
              <div
                v-for="method in paymentMethods"
                :key="method.name"
                class="flex items-center gap-3 p-3 border rounded-lg"
              >
                <div class="flex-1 text-start">
                  <label class="text-sm font-medium text-gray-700">
                    {{ method.mode_of_payment }}
                  </label>
                </div>
                <div class="w-32">
                  <Input
                    v-model="openingBalances[method.mode_of_payment]"
                    type="number"
                    placeholder="0.00"
                    step="0.01"
                    min="0"
                  />
                </div>
              </div>
            </div>

            <div v-else class="text-center py-4 text-gray-500">
              <p class="text-sm">{{ __('No payment methods configured for this POS Profile') }}</p>
            </div>
          </div>

          <div v-if="dialogDataResource.error" class="rounded-md bg-red-50 p-4">
            <p class="text-sm text-red-800">{{ dialogDataResource.error }}</p>
          </div>

          <div v-if="createShiftResource.error" class="rounded-md bg-red-50 p-4">
            <p class="text-sm text-red-800">{{ createShiftResource.error }}</p>
          </div>
        </div>

        <!-- Step 3: Resume or Open New -->
        <div v-if="step === 3" class="flex flex-col gap-4">
          <div class="text-center">
            <div class="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-blue-100 mb-4">
              <svg class="h-6 w-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <h3 class="text-lg font-medium text-gray-900 mb-2">{{ __('Existing Shift Found') }}</h3>
            <p class="text-sm text-gray-500 mb-6">
              {{ __('You have an open shift. Would you like to resume it or close it and open a new one?') }}
            </p>

            <div v-if="existingShift" class="bg-gray-50 rounded-lg p-4 mb-6">
              <div class="text-sm text-gray-600">
                  <TranslatedHTML
                    :tag="'p'"
                    :inner="__('&lt;strong&gt;POS Profile:&lt;/strong&gt; {0}', [existingShift.pos_profile?.name])"
                  />
                  <div class="h-2"></div>
                  <TranslatedHTML
                    :tag="'p'"
                    :inner="__('&lt;strong&gt;Opened:&lt;/strong&gt; {0}', [formatDateTime(existingShift.pos_opening_shift?.period_start_date)])"
                  />
              </div>
            </div>

            <div class="flex gap-3 justify-center">
              <Button variant="solid" theme="blue" @click="resumeShift">
                {{ __('Resume Shift') }}
              </Button>
              <Button
                variant="subtle"
                theme="gray"
                @click="closeAndOpenNew"
                :disabled="closingExistingShift"
              >
                {{ __('Close & Open New') }}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <template #actions>
      <div class="flex justify-between w-full">
        <Button v-if="step > 1 && step !== 3" variant="subtle" @click="step--">
          {{ __('Back') }}
        </Button>
        <div v-else></div>

        <div class="flex gap-2">
          <Button variant="subtle" @click="closeDialog('cancelled')" :disabled="createShiftResource.loading">
            {{ __('Cancel') }}
          </Button>
          <Button
            v-if="step === 1"
            variant="solid"
            theme="blue"
            @click="enterOrNext"
            :disabled="!selectedProfile"
            :loading="switchShiftResource.loading"
          >
            {{ selectedProfile?.shift_status === 'open' ? __('Enter Shift') : __('Next') }}
          </Button>
          <Button
            v-if="step === 2"
            variant="solid"
            theme="blue"
            @click="openShift"
            :loading="createShiftResource.loading"
          >
            {{ __('Open Shift') }}
          </Button>
        </div>
      </div>
    </template>
  </Dialog>

  <ShiftClosingDialog
    v-if="existingShift"
    v-model="showClosingDialog"
    :opening-shift="existingShift?.pos_opening_shift?.name"
    @shift-closed="handleExistingShiftClosed"
  />
</template>

<script setup>
import { Button, Dialog, Input } from "frappe-ui"
import { createResource } from "frappe-ui"
import { computed, ref, watch } from "vue"
import { useShift } from "../composables/useShift"
import { useFormatters } from "../composables/useFormatters"
import ShiftClosingDialog from "./ShiftClosingDialog.vue"
import TranslatedHTML from "./common/TranslatedHTML.vue"
import { syncPendingOperations } from "@/utils/offline"

const props = defineProps({
	modelValue: Boolean,
})

const emit = defineEmits(["update:modelValue", "shift-opened", "dialog-closed"])

const open = computed({
	get: () => props.modelValue,
	set: (value) => emit("update:modelValue", value),
})

const {
	createOpeningShift,
	checkOpeningShift,
	getAvailableShifts,
	switchShift,
	currentShift,
} = useShift()
const { formatDateTime } = useFormatters()

const step = ref(1)
const selectedProfile = ref(null)
const openingBalances = ref({})
const existingShift = ref(null)
const showClosingDialog = ref(false)
const closingExistingShift = ref(false)
const restartProfileName = ref(null)

function getPendingCloseMarker() {
	try {
		return JSON.parse(localStorage.getItem("pos_shift_pending_close") || "null")
	} catch {
		return null
	}
}

const availableShiftsResource = getAvailableShifts
const switchShiftResource = switchShift
const availableProfiles = computed(() => availableShiftsResource.data?.profiles || [])

// Get dialog data (payment methods)
const dialogDataResource = createResource({
	url: "pos_next.api.shifts.get_opening_dialog_data",
	auto: false,
})

// Create shift resource
const createShiftResource = createOpeningShift

// Computed payment methods for selected profile
const paymentMethods = computed(() => {
	if (!dialogDataResource.data || !selectedProfile.value) return []

	return (dialogDataResource.data.payments_method || []).filter(
		(method) => method.parent === selectedProfile.value.name,
	)
})

// Watch dialog open state
// Use { immediate: true } to ensure initDialog runs even when
// the component mounts with open already true (e.g., after logout with dialog open)
watch(
	open,
	(isOpen) => {
		if (isOpen) {
			initDialog()
		} else {
			resetDialog()
		}
	},
	{ immediate: true },
)

watch(showClosingDialog, (isOpen) => {
	closingExistingShift.value = isOpen
	if (!isOpen && existingShift.value) {
		restartProfileName.value = null
	}
})

async function initDialog() {
	step.value = 1
	selectedProfile.value = null
	existingShift.value = null
	openingBalances.value = {}
	dialogDataResource.reset()

	try {
		const dialogPreload = dialogDataResource.fetch().catch(() => null)

		if (getPendingCloseMarker()) {
			await Promise.all([
				availableShiftsResource.fetch(),
				dialogPreload,
				syncPendingOperations().catch((error) => {
					console.debug("Pending shift close still waiting for sync", error)
				}),
			])
		} else {
			await Promise.all([
				availableShiftsResource.fetch(),
				dialogPreload,
			])
		}

		// When multi-shift is disabled, keep the classic single-shift resume/close prompt
		if (!availableShiftsResource.data?.multi_shift_enabled && !getPendingCloseMarker()) {
			const checkResult = await checkOpeningShift.fetch()
			if (checkResult) {
				existingShift.value = checkResult
				step.value = 3
				return
			}
		}

		// Pre-select the currently active profile if one is already open in this session
		if (currentShift.value?.pos_profile && availableProfiles.value.length > 0) {
			const active = availableProfiles.value.find(
				(p) => p.name === currentShift.value.pos_profile,
			)
			if (active) {
				selectedProfile.value = active
			}
		}
	} catch (error) {
		console.error("Error initializing shift dialog:", error)
	}
}

function resetDialog() {
	step.value = 1
	selectedProfile.value = null
	openingBalances.value = {}
	existingShift.value = null
	availableShiftsResource.reset()
	switchShiftResource.reset()
	dialogDataResource.reset()
	createShiftResource.reset()
}

function selectPosProfile(profile) {
	selectedProfile.value = profile
}

async function enterOrNext() {
	if (!selectedProfile.value) return

	if (selectedProfile.value.shift_status === "open" && selectedProfile.value.open_shift?.name) {
		try {
			await switchShiftResource.submit({
				opening_shift: selectedProfile.value.open_shift.name,
			})
			emit("shift-opened")
			closeDialog("shift-opened")
		} catch (error) {
			console.error("Error entering open shift:", error)
		}
		return
	}

	await nextStep()
}

async function nextStep() {
	if (step.value === 1 && selectedProfile.value) {
		if (!dialogDataResource.data) {
			await dialogDataResource.fetch()
		}
		step.value = 2
	}
}

async function openShift() {
	if (!selectedProfile.value) return

	if (getPendingCloseMarker()) {
		window.frappe?.msgprint?.({
			title: __("Shift close pending sync"),
			message: __("The previous shift was closed locally. Connect to the server and wait for the close to sync before opening a new shift."),
			indicator: "orange",
		})
		return
	}

	// Prepare balance details
	const balance_details = paymentMethods.value.map((method) => ({
		mode_of_payment: method.mode_of_payment,
		opening_amount: Number.parseFloat(
			openingBalances.value[method.mode_of_payment] || 0,
		),
	}))

	try {
		await createShiftResource.submit({
			pos_profile: selectedProfile.value.name,
			company: selectedProfile.value.company,
			balance_details,
		})

		emit("shift-opened")
		closeDialog("shift-opened")
	} catch (error) {
		console.error("Error opening shift:", error)
	}
}

function resumeShift() {
	emit("shift-opened")
	closeDialog("resumed")
}

function closeAndOpenNew() {
	if (!existingShift.value?.pos_opening_shift?.name) {
		return
	}

	restartProfileName.value = existingShift.value.pos_profile?.name || null
	showClosingDialog.value = true
}

function closeDialog(reason) {
	open.value = false
	emit("dialog-closed", { reason })
}

async function handleExistingShiftClosed() {
	showClosingDialog.value = false
	if (getPendingCloseMarker()) {
		restartProfileName.value = null
		existingShift.value = null
		closeDialog("shift-close-pending-sync")
		return
	}
	const profileToRestore = restartProfileName.value
	restartProfileName.value = null
	existingShift.value = null
	step.value = 1
	openingBalances.value = {}

	await checkOpeningShift.fetch()

	await availableShiftsResource.fetch()

	if (profileToRestore) {
		const matchedProfile = availableProfiles.value.find(
			(profile) => profile.name === profileToRestore,
		)

		if (matchedProfile) {
			selectedProfile.value = matchedProfile
			await dialogDataResource.fetch()
			step.value = 2
		}
	}
}
</script>
