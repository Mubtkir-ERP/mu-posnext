import { createResource } from "frappe-ui"
import { defineStore } from "pinia"
import { computed, ref } from "vue"
import { useBootstrapStore } from "./bootstrap"
import { getSetting, setSetting } from "@/utils/offline/db"
import { ensureProfileCacheScope } from "@/utils/offline/cache"

export const usePOSSettingsStore = defineStore("posSettings", () => {
	// State
	const settings = ref({
		pos_profile: "",
		enabled: 0,
		tax_inclusive: 0,
		// Wallet & Loyalty Settings
		enable_loyalty_program: 0,
		default_loyalty_program: "",
		wallet_account: "",
		auto_create_wallet: 1,
		loyalty_to_wallet: 1,
		// General Settings
		max_discount_allowed: 0,
		use_percentage_discount: 0,
		allow_user_to_edit_additional_discount: 0,
		allow_user_to_edit_item_discount: 1, // Allow item-level discounts
		allow_user_to_edit_rate: 0, // Allow rate editing in edit dialog
		disable_rounded_total: 1, // Disable rounding for accurate totals
		allow_rate_change: 0, // Allow user to edit item rate
		allow_credit_sale: 0,
		allow_customer_credit_payment: 0,
		allow_return: 0,
		allow_write_off_change: 0,
		allow_partial_payment: 0,
		use_exact_amount: 0,
		// Display Settings
		default_card_view: 0,
		display_item_code: 0,
		show_customer_balance: 0,
		hide_expected_amount: 0,
		display_discount_percentage: 0,
		display_discount_amount: 0,
		show_variants_as_items: 0,
		// Operations
		allow_sales_order: 0,
		allow_select_sales_order: 0,
		create_only_sales_order: 0,
		direct_credit_sales_order: 0,
		allow_return_without_invoice: 0,
		allow_free_batch_return: 0,
		allow_print_draft_invoices: 0,
		mu_enable_order_status: 1,
		mu_enable_multi_shift: 0,
		allow_customer_qr_scan: 1,
		mu_hide_delivery_prices: 0,
		mu_enable_gas_mode: 0,
		mu_enable_whatsapp_digital_receipt: 0,
		mu_enable_restaurant_mode: 0,
		mu_restaurant_allow_order_type: 1,
		mu_restaurant_allow_modifiers: 1,
		mu_restaurant_allow_kitchen_printers: 1,
		mu_restaurant_order_number_start: "",
		// Pricing & Display
		decimal_precision: "2",
		// Customer Settings
		default_customer_group: "",
		allow_customer_purchase_order: 0,
		allow_duplicate_customer_names: 0,
		fetch_coupon: 0,
		// Printing
		allow_print_last_invoice: 0,
		silent_print: 0,
		print_receipt_on_order_complete: 0,
		// Product Settings
		hide_unavailable_items: 0,
		// Operations
		allow_delete_draft_invoices: 0,
		// Stock Sync (stored in POS Settings)
		enable_auto_stock_sync: 0,
		stock_sync_interval: 60,
		// Delivery
		use_delivery_charges: 0,
		auto_set_delivery_charges: 0,
		// Advanced Settings
		use_limit_search: 0,
		search_limit: 1000,
		allow_submissions_in_background_job: 0,
		allow_delete_offline_invoice: 0,
		allow_change_posting_date: 0,
		// Miscellaneous
		input_qty: 0,
		allow_negative_stock: 0,
		_global_allow_negative_stock: 0,
		// Sales Persons
		enable_sales_persons: "Disabled",
		// Security
		enable_session_lock: 0,
		session_lock_timeout: 5,
		// Customer Display
		customer_display_enabled: 0,
		customer_display_company_name: "",
		customer_display_welcome_text: "Welcome",
		customer_display_pos_location: "",
		customer_display_theme: "Dark",
		customer_display_size_mode: "Auto",
		customer_display_currency_label: "SAR",
		customer_display_idle_mode: "Welcome",
		customer_display_idle_image: "",
		customer_display_idle_video: "",
		customer_display_overlay_enabled: 0,
		customer_display_overlay_text: "",
		customer_display_overlay_type: "Scrolling",
		customer_display_overlay_on: "All",
		customer_display_overlay_position: "Bottom",
		customer_display_overlay_text_color: "#FFFFFF",
		customer_display_overlay_background_color: "#000000",
		customer_display_overlay_opacity: 65,
		customer_display_overlay_font_size: 28,
		customer_display_overlay_scroll_speed: "Normal",
		cd_enable_thank_you: 1,
		customer_display_thank_you_title: "Thank You",
		customer_display_thank_you_message: "Thank you for shopping with us",
		customer_display_thank_you_duration: 5,
		cd_show_company_name: 1,
		cd_show_welcome_text: 1,
		cd_show_pos_location: 1,
		cd_show_pos_number: 1,
		cd_show_product_image: 1,
		cd_show_item_name: 1,
		cd_show_barcode: 1,
		cd_show_quantity: 1,
		cd_show_original_price: 1,
		cd_show_discount_amount: 1,
		cd_show_discount_percentage: 0,
		cd_show_final_price: 1,
		cd_show_running_qty: 1,
		cd_show_subtotal: 1,
		cd_show_total_discount: 1,
		cd_show_grand_total: 1,
		cd_show_customer_name: 1,
		cd_customer_name_mode: "First Name",
		cd_show_loyalty_points: 1,
		cd_show_loyalty_earned: 1,
		cd_show_customer_credit: 1,
		cd_show_payment_method: 1,
		cd_show_amount_paid: 1,
		cd_show_remaining_balance: 1,
		cd_show_change: 1,
		cd_show_invoice_number: 1,
	})

	const isLoading = ref(false)
	const isLoaded = ref(false)

	// Computed - Customer Display
	const customerDisplayEnabled = computed(() =>
		Boolean(Number(settings.value.customer_display_enabled || 0)),
	)

	// Computed - Wallet & Loyalty Settings
	const enableLoyaltyProgram = computed(() =>
		Boolean(settings.value.enable_loyalty_program),
	)
	const defaultLoyaltyProgram = computed(() =>
		settings.value.default_loyalty_program || "",
	)
	const walletAccount = computed(() =>
		settings.value.wallet_account || "",
	)
	const autoCreateWallet = computed(() =>
		Boolean(settings.value.auto_create_wallet),
	)
	const loyaltyToWallet = computed(() =>
		Boolean(settings.value.loyalty_to_wallet),
	)

	// Computed - General Settings
	const isEnabled = computed(() => Boolean(settings.value.enabled))
	const maxDiscountAllowed = computed(
		() => Number.parseFloat(settings.value.max_discount_allowed) || 0,
	)
	const usePercentageDiscount = computed(() =>
		Boolean(settings.value.use_percentage_discount),
	)
	const allowAdditionalDiscount = computed(() =>
		Boolean(settings.value.allow_user_to_edit_additional_discount),
	)
	const allowItemDiscount = computed(() =>
		Boolean(settings.value.allow_user_to_edit_item_discount),
	)
	// Rate editing is governed by the POS Profile only (قرار الجرد):
	// the server already returns the effective value from allow_rate_change.
	const allowRateChange = computed(() =>
		Boolean(settings.value.allow_rate_change) || Boolean(settings.value.allow_user_to_edit_rate),
	)
	const allowUserToEditRate = computed(() =>
		Boolean(settings.value.allow_user_to_edit_rate) || Boolean(settings.value.allow_rate_change),
	)
	const disableRoundedTotal = computed(() =>
		Boolean(settings.value.disable_rounded_total),
	)
	const allowCreditSale = computed(() =>
		Boolean(settings.value.allow_credit_sale),
	)
	const allowCustomerCreditPayment = computed(() =>
		Boolean(settings.value.allow_customer_credit_payment),
	)
	const allowReturn = computed(() => Boolean(settings.value.allow_return))
	const allowWriteOffChange = computed(() =>
		Boolean(settings.value.allow_write_off_change),
	)
	const allowPartialPayment = computed(() =>
		Boolean(settings.value.allow_partial_payment),
	)
	const useExactAmount = computed(() =>
		Boolean(settings.value.use_exact_amount),
	)

	// Computed - Display Settings
	const defaultCardView = computed(() =>
		Boolean(settings.value.default_card_view),
	)
	const displayItemCode = computed(() =>
		Boolean(settings.value.display_item_code),
	)
	const showCustomerBalance = computed(() =>
		Boolean(settings.value.show_customer_balance),
	)
	const hideExpectedAmount = computed(() =>
		Boolean(settings.value.hide_expected_amount),
	)
	const displayDiscountPercentage = computed(() =>
		Boolean(settings.value.display_discount_percentage),
	)
	const displayDiscountAmount = computed(() =>
		Boolean(settings.value.display_discount_amount),
	)
	const showVariantsAsItems = computed(() =>
		Boolean(settings.value.show_variants_as_items),
	)

	// Computed - Operations
	const allowSalesOrder = computed(() =>
		Boolean(settings.value.allow_sales_order),
	)
	const allowSelectSalesOrder = computed(() =>
		Boolean(settings.value.allow_select_sales_order),
	)
	const createOnlySalesOrder = computed(() =>
		Boolean(settings.value.create_only_sales_order),
	)
	const directCreditSalesOrder = computed(() =>
		Boolean(settings.value.direct_credit_sales_order),
	)
	const hideDeliveryDate = computed(() =>
		Boolean(settings.value.mu_hide_delivery_date),
	)
	const hideCustomerDebt = computed(() =>
		Boolean(settings.value.mu_hide_customer_debt),
	)
	const allowReturnWithoutInvoice = computed(() =>
		Boolean(settings.value.allow_return_without_invoice),
	)
	const allowFreeBatchReturn = computed(() =>
		Boolean(settings.value.allow_free_batch_return),
	)
	const allowPrintDraftInvoices = computed(() =>
		Boolean(settings.value.allow_print_draft_invoices),
	)
	const enableMultiShift = computed(() =>
		Boolean(settings.value.mu_enable_multi_shift),
	)
	// Order-status feature toggle (shown on invoice cards). Defaults ON when the
	// field is absent so existing setups keep their current behaviour.
	const enableOrderStatus = computed(() =>
		settings.value.mu_enable_order_status === undefined
			? true
			: Boolean(settings.value.mu_enable_order_status),
	)
	// Gas distribution mode toggle
	const enableGasMode = computed(() =>
		Boolean(settings.value.mu_enable_gas_mode),
	)
	const whatsappDigitalReceiptEnabled = computed(() =>
		Boolean(Number(settings.value.mu_enable_whatsapp_digital_receipt)),
	)
	const allowCustomerQrScan = computed(() =>
		settings.value.allow_customer_qr_scan === undefined
			? true
			: Boolean(Number(settings.value.allow_customer_qr_scan)),
	)
	// Restaurant mode toggles
	const enableRestaurantMode = computed(() =>
		Boolean(Number(settings.value.mu_enable_restaurant_mode)),
	)
	const restaurantAllowOrderType = computed(() =>
		enableRestaurantMode.value &&
		(settings.value.mu_restaurant_allow_order_type === undefined
			? true
			: Boolean(Number(settings.value.mu_restaurant_allow_order_type))),
	)
	const restaurantAllowModifiers = computed(() =>
		enableRestaurantMode.value &&
		(settings.value.mu_restaurant_allow_modifiers === undefined
			? true
			: Boolean(Number(settings.value.mu_restaurant_allow_modifiers))),
	)
	const restaurantAllowKitchenPrinters = computed(() =>
		enableRestaurantMode.value &&
		(settings.value.mu_restaurant_allow_kitchen_printers === undefined
			? true
			: Boolean(Number(settings.value.mu_restaurant_allow_kitchen_printers))),
	)

	// Computed - Pricing & Display
	const decimalPrecision = computed(
		() => Number.parseInt(settings.value.decimal_precision) || 2,
	)

	// Computed - Customer Settings
	const defaultCustomerGroup = computed(() =>
		settings.value.default_customer_group || "",
	)
	const allowCustomerPurchaseOrder = computed(() =>
		Boolean(settings.value.allow_customer_purchase_order),
	)
	const allowDuplicateCustomerNames = computed(() =>
		Boolean(settings.value.allow_duplicate_customer_names),
	)
	const fetchCoupon = computed(() => Boolean(settings.value.fetch_coupon))

	// Computed - Printing
	const allowPrintLastInvoice = computed(() =>
		Boolean(settings.value.allow_print_last_invoice),
	)
	// Silent print follows the POS Settings value (قرار الجرد: إدارة الطباعة
	// الصامتة من شاشة الإعدادات الأصلية؛ أُزيلت شاشة التفضيلات الموازية).
	const silentPrint = computed(() => Boolean(settings.value.silent_print))
	const printReceiptOnOrderComplete = computed(() =>
		Boolean(settings.value.print_receipt_on_order_complete),
	)

	// Computed - Delivery
	const useDeliveryCharges = computed(() =>
		Boolean(settings.value.use_delivery_charges),
	)
	const autoSetDeliveryCharges = computed(() =>
		Boolean(settings.value.auto_set_delivery_charges),
	)

	// Computed - Advanced Settings
	const useLimitSearch = computed(() =>
		Boolean(settings.value.use_limit_search),
	)
	const searchLimit = computed(
		() => Number.parseInt(settings.value.search_limit) || 1000,
	)
	const allowSubmissionsInBackgroundJob = computed(() =>
		Boolean(settings.value.allow_submissions_in_background_job),
	)
	const allowDeleteOfflineInvoice = computed(() =>
		Boolean(settings.value.allow_delete_offline_invoice),
	)
	const allowChangePostingDate = computed(() =>
		Boolean(settings.value.allow_change_posting_date),
	)

	// Computed - Miscellaneous
	const inputQty = computed(() => Boolean(settings.value.input_qty))
	const allowNegativeStock = computed(() =>
		Boolean(settings.value._global_allow_negative_stock ?? settings.value.allow_negative_stock),
	)

	// Computed - Sales Persons
	const enableSalesPersons = computed(() =>
		settings.value.enable_sales_persons !== "Disabled"
	)
	const salesPersonsMode = computed(() =>
		settings.value.enable_sales_persons || "Disabled"
	)
	const isSingleSalesPerson = computed(() =>
		settings.value.enable_sales_persons === "Single"
	)
	const isMultipleSalesPersons = computed(() =>
		settings.value.enable_sales_persons === "Multiple"
	)

	// Computed - Security
	const enableSessionLock = computed(() =>
		Boolean(settings.value.enable_session_lock),
	)
	const sessionLockTimeout = computed(
		() => Number.parseInt(settings.value.session_lock_timeout) || 5,
	)

	// Resource
	const settingsResource = createResource({
		url: "pos_next.pos_next.doctype.pos_settings.pos_settings.get_pos_settings",
		onSuccess(data) {
			if (data) {
				const profile = settings.value.pos_profile
				Object.assign(settings.value, data, { pos_profile: profile })
				isLoaded.value = true
				if (profile) {
					setSetting(`pos_settings_${profile}`, {
						data: JSON.parse(JSON.stringify(settings.value)),
						cached_at: Date.now(),
					}).catch(() => {})
				}
			}
			isLoading.value = false
		},
		onError(error) {
			isLoading.value = false
		},
	})

	// Actions
	async function loadSettings(posProfile) {
		if (!posProfile) {
			return false
		}

		isLoading.value = true
		const previousProfile = settings.value.pos_profile
		if (previousProfile && previousProfile !== posProfile) {
			resetSettings()
		}
		settings.value.pos_profile = posProfile

		// Profile-specific operational data must never leak into another profile.
		await ensureProfileCacheScope(posProfile)

		// OPTIMIZATION: use bootstrap only when it belongs to this exact profile.
		try {
			const bootstrapStore = useBootstrapStore()
			const preloadedProfile = bootstrapStore.getPreloadedPOSProfile()
			const preloadedSettings = bootstrapStore.getPreloadedPOSSettings()
			if (
				preloadedProfile?.name === posProfile &&
				preloadedSettings &&
				Object.keys(preloadedSettings).length > 0
			) {
				Object.assign(settings.value, preloadedSettings, { pos_profile: posProfile })
				isLoaded.value = true
				isLoading.value = false
				await setSetting(`pos_settings_${posProfile}`, {
					data: JSON.parse(JSON.stringify(settings.value)),
					cached_at: Date.now(),
				})
				return true
			}
		} catch {
			// Bootstrap store may not be available, fall through to API/cache.
		}

		try {
			await settingsResource.submit({ pos_profile: posProfile })
			return true
		} catch {
			// Weak/offline connection: use only a cache created for this same profile.
			const cached = await getSetting(`pos_settings_${posProfile}`, null)
			if (cached?.data) {
				Object.assign(settings.value, cached.data, { pos_profile: posProfile })
				isLoaded.value = true
				isLoading.value = false
				return true
			}
			isLoading.value = false
			return false
		}
	}

	function resetSettings() {
		settings.value = {
			pos_profile: "",
			enabled: 0,
			tax_inclusive: 0,
			// Wallet & Loyalty Settings
			enable_loyalty_program: 0,
			default_loyalty_program: "",
			wallet_account: "",
			auto_create_wallet: 1,
			loyalty_to_wallet: 1,
			// General Settings
			max_discount_allowed: 0,
			use_percentage_discount: 0,
			allow_user_to_edit_additional_discount: 0,
			allow_user_to_edit_item_discount: 1,
			allow_user_to_edit_rate: 0,
			disable_rounded_total: 1,
			allow_rate_change: 0,
			allow_credit_sale: 0,
			allow_customer_credit_payment: 0,
			allow_return: 0,
			allow_write_off_change: 0,
			allow_partial_payment: 0,
			use_exact_amount: 0,
			default_card_view: 0,
			display_item_code: 0,
			show_customer_balance: 0,
			hide_expected_amount: 0,
			display_discount_percentage: 0,
			display_discount_amount: 0,
			show_variants_as_items: 0,
			allow_sales_order: 0,
			allow_select_sales_order: 0,
			create_only_sales_order: 0,
		direct_credit_sales_order: 0,
			allow_return_without_invoice: 0,
			allow_free_batch_return: 0,
			allow_print_draft_invoices: 0,
			decimal_precision: "2",
			default_customer_group: "",
			allow_customer_purchase_order: 0,
			allow_duplicate_customer_names: 0,
			fetch_coupon: 0,
			allow_print_last_invoice: 0,
			silent_print: 0,
			print_receipt_on_order_complete: 0,
			hide_unavailable_items: 0,
			allow_delete_draft_invoices: 0,
			enable_auto_stock_sync: 0,
			stock_sync_interval: 60,
			use_delivery_charges: 0,
			auto_set_delivery_charges: 0,
			use_limit_search: 0,
			search_limit: 1000,
			allow_submissions_in_background_job: 0,
			allow_delete_offline_invoice: 0,
			allow_change_posting_date: 0,
			input_qty: 0,
			allow_negative_stock: 0,
			_global_allow_negative_stock: 0,
			enable_sales_persons: "Disabled",
			// Security
			enable_session_lock: 0,
			session_lock_timeout: 5,
		}
		isLoaded.value = false
	}

	/**
	 * Validate discount amount against max discount setting
	 * @param {number} discountPercentage - The discount percentage to validate
	 * @returns {boolean} - True if discount is allowed, false otherwise
	 */
	function validateDiscount(discountPercentage) {
		// Branch ceiling comes from POS Profile (mu_max_discount_percent); 0 = unlimited.
		if (maxDiscountAllowed.value === 0) {
			return true
		}

		return discountPercentage <= maxDiscountAllowed.value
	}

	/**
	 * Check if negative stock is allowed
	 * @returns {boolean} - True if negative stock is allowed
	 */
	function isNegativeStockAllowed() {
		return isEnabled.value && allowNegativeStock.value
	}

	/**
	 * Check if stock validation should be enforced
	 * @returns {boolean} - True if stock validation should prevent negative stock
	 */
	function shouldEnforceStockValidation() {
		return isEnabled.value && !allowNegativeStock.value
	}

	/**
	 * Force reload settings from server
	 * This is called when settings are changed in the settings dialog
	 * to ensure all components have the latest settings immediately
	 */
	async function reloadSettings() {
		const profile = settings.value.pos_profile
		if (!profile) return false

		isLoading.value = true
		try {
			await settingsResource.submit({ pos_profile: profile })
			return true
		} catch {
			// Keep the last known settings for this profile; never substitute another profile.
			const cached = await getSetting(`pos_settings_${profile}`, null)
			if (cached?.data) {
				Object.assign(settings.value, cached.data, { pos_profile: profile })
				isLoaded.value = true
			}
			isLoading.value = false
			return Boolean(cached?.data)
		}
	}


	return {
		// State
		settings,
		isLoading,
		isLoaded,

		// Computed - Wallet & Loyalty Settings
		enableLoyaltyProgram,
		defaultLoyaltyProgram,
		walletAccount,
		autoCreateWallet,
		loyaltyToWallet,

		// Computed - General Settings
		isEnabled,
		maxDiscountAllowed,
		usePercentageDiscount,
		allowAdditionalDiscount,
		allowItemDiscount,
		allowRateChange,
		allowUserToEditRate,
		disableRoundedTotal,
		allowCreditSale,
		allowCustomerCreditPayment,
		allowReturn,
		allowWriteOffChange,
		allowPartialPayment,
		useExactAmount,

		// Computed - Display Settings
		defaultCardView,
		displayItemCode,
		showCustomerBalance,
		hideExpectedAmount,
		displayDiscountPercentage,
		displayDiscountAmount,
		showVariantsAsItems,

		// Computed - Operations
		allowSalesOrder,
		allowSelectSalesOrder,
		createOnlySalesOrder,
		directCreditSalesOrder,
		hideDeliveryDate,
		hideCustomerDebt,
		allowReturnWithoutInvoice,
		enableOrderStatus,
		allowCustomerQrScan,
		enableGasMode,
		whatsappDigitalReceiptEnabled,
		enableRestaurantMode,
		restaurantAllowOrderType,
		restaurantAllowModifiers,
		restaurantAllowKitchenPrinters,
		allowFreeBatchReturn,
		allowPrintDraftInvoices,
		enableMultiShift,

		// Computed - Pricing & Display
		decimalPrecision,

		// Computed - Customer Settings
		defaultCustomerGroup,
		allowCustomerPurchaseOrder,
		allowDuplicateCustomerNames,
		fetchCoupon,
		allowPrintLastInvoice,
		silentPrint,
		printReceiptOnOrderComplete,

		// Computed - Delivery
		useDeliveryCharges,
		autoSetDeliveryCharges,

		// Computed - Advanced Settings
		useLimitSearch,
		searchLimit,
		allowSubmissionsInBackgroundJob,
		allowDeleteOfflineInvoice,
		allowChangePostingDate,

		// Computed - Miscellaneous
		inputQty,
		allowNegativeStock,

		// Computed - Sales Persons
		enableSalesPersons,
		salesPersonsMode,
		isSingleSalesPerson,
		isMultipleSalesPersons,

		// Computed - Security
		enableSessionLock,
		sessionLockTimeout,

		// Computed - Customer Display
		customerDisplayEnabled,

		// Actions
		loadSettings,
		reloadSettings,
		resetSettings,
		validateDiscount,
		isNegativeStockAllowed,
		shouldEnforceStockValidation,
	}
})
