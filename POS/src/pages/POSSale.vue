<template>
	<div
		class="flex flex-col bg-gray-50 overflow-x-hidden"
		style="height: 100vh; max-height: 100vh"
	>
		<!-- Loading State -->
		<LoadingSpinner v-if="uiStore.isLoading" />

		<!-- Main App -->
		<template v-else>
			<!-- Header -->
			<POSHeader
				:current-time="shiftStore.currentTime"
				:shift-duration="shiftStore.shiftDuration"
				:has-open-shift="shiftStore.hasOpenShift"
				:profile-name="shiftStore.profileName"
				:user-name="userName"
				:user-image="userImage"
				:is-offline="offlineStore.isOffline"
				:is-syncing="offlineStore.isSyncing"
				:pending-invoices-count="offlineStore.pendingInvoicesCount"
				:is-any-dialog-open="uiStore.isAnyDialogOpen"
				:cache-syncing="itemStore.cacheSyncing"
				:cache-stats="itemStore.cacheStats"
				:stock-sync-active="isStockSyncActive"
				:is-refreshing="stockStore.refreshing"
				:silent-print-enabled="posSettingsStore.silentPrint"
				:qz-connected="qzConnected"
				:show-cash-disbursement="profilePrintOptions.allowCashExpense && shiftStore.hasOpenShift && canAccessShiftActions"
				:show-voucher-redeem="profilePrintOptions.voucherEnabled && shiftStore.hasOpenShift && canAccessShiftActions"
				:voucher-balance="voucherBalance"
				:customer-display-enabled="posSettingsStore.customerDisplayEnabled"
				@sync-click="handleSyncClick"
				@cash-disbursement-click="handleOpenCashDisbursement"
				@voucher-redeem-click="showVoucherRedeem = true"
				@customer-display-click="customerDisplayStore.openDisplayWindow({ preferSecondary: true })"
				@printer-click="openHistoryDialog"
				@go-home="goHome"
				@refresh-click="handleRefresh"
				@clear-cache="handleClearCache"
				@logout="uiStore.showLogoutDialog = true"
				@menu-opened="handleUserMenuOpened"
				@menu-closed="showShiftSwitcher = false"
			>
				<template #menu-items>
					<!-- Switch Shift (side flyout submenu when Multi-Shift is enabled) -->
					<div
						v-if="shiftStore.hasOpenShift && posSettingsStore.enableMultiShift"
						class="relative border-b border-gray-100 pb-1 mb-1"
						@mouseenter="showShiftSwitcher = true"
						@mouseleave="showShiftSwitcher = false"
					>
						<button
							@click.stop="showShiftSwitcher = !showShiftSwitcher"
							class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-blue-50 flex items-center justify-between gap-2 transition-colors"
						>
							<div class="flex items-center gap-3">
								<svg
									class="w-5 h-5 text-indigo-600"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"
									/>
								</svg>
								<span>{{ __("Switch Shift") }}</span>
							</div>
							<svg
								class="w-4 h-4 text-gray-400 rtl:rotate-180"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
							>
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"/>
							</svg>
						</button>

						<div
							v-if="showShiftSwitcher"
							class="sm:absolute sm:top-0 sm:end-full sm:me-1 sm:w-64 bg-white sm:rounded-xl sm:shadow-xl sm:border sm:border-gray-200 border-t border-gray-100 py-1.5 max-h-72 overflow-y-auto z-[260]"
						>
							<div
								v-if="shiftStore.getAvailableShifts?.loading"
								class="px-4 py-2.5 text-xs text-gray-500 text-center"
							>
								{{ __("Loading...") }}
							</div>
							<template v-else-if="shiftStore.availableOpenShifts.length > 0">
								<button
									v-for="shift in shiftStore.availableOpenShifts"
									:key="shift.name"
									@click="handleSwitchShift(shift.name)"
									class="w-full text-start px-3.5 py-2 text-xs flex items-center justify-between gap-2 transition-colors"
									:class="shift.name === shiftStore.currentShift?.name
										? 'bg-blue-50 text-blue-700 font-semibold'
										: 'text-gray-700 hover:bg-gray-100'"
								>
									<div class="min-w-0">
										<p class="truncate">{{ shift.pos_profile }}</p>
										<p class="text-[11px] text-gray-500 truncate">
											{{ shift.user_full_name || shift.user }}
										</p>
									</div>
									<span
										v-if="shift.name === shiftStore.currentShift?.name"
										class="w-2 h-2 rounded-full bg-green-500 shrink-0"
									></span>
								</button>
							</template>
							<div
								v-else
								class="px-4 py-2.5 text-xs text-gray-500 text-center"
							>
								{{ __("No open shifts") }}
							</div>
						</div>
					</div>

					<button
						v-if="shiftStore.hasOpenShift"
						@click="uiStore.showOpenShiftDialog = true"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-blue-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-blue-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
						<span>{{ __("View Shift") }}</span>
					</button>
					<button
						v-if="canAccessShiftActions"
						@click="openDraftDialog"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-purple-50 flex items-center gap-3 transition-colors relative"
					>
						<svg
							class="w-5 h-5 text-purple-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
							/>
						</svg>
						<span>{{ __("Draft Invoices") }}</span>
						<span
							v-if="draftsStore.draftsCount > 0"
							class="ms-auto text-xs bg-purple-600 text-white px-1.5 py-0.5 rounded-full"
						>
							{{ draftsStore.draftsCount }}
						</span>
					</button>
					<button
						v-if="canAccessShiftActions"
						@click="openHistoryDialog"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-indigo-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-indigo-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
							/>
						</svg>
						<span>{{ __("Invoice History") }}</span>
					</button>
					<button
						v-if="offlineStore.pendingInvoicesCount > 0"
						@click="
							uiStore.showOfflineInvoicesDialog = true;
							offlineStore.loadPendingInvoices();
						"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-orange-50 flex items-center gap-3 transition-colors relative"
					>
						<svg
							class="w-5 h-5 text-orange-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
						<span>{{ __("Offline Invoices") }}</span>
						<span
							class="ms-auto text-xs bg-orange-600 text-white px-1.5 py-0.5 rounded-full"
						>
							{{ offlineStore.pendingInvoicesCount }}
						</span>
					</button>
					<button
						v-if="canAccessShiftActions"
						@click="openReturnDialog"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-red-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-red-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6"
							/>
						</svg>
						<span>{{ __("Return Invoice") }}</span>
					</button>
					<button
						v-if="canAccessShiftActions && canSwitchToDesk"
						@click="switchToDesk"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-emerald-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-emerald-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M3 7h18M3 12h18M3 17h18"
							/>
						</svg>
						<span>{{ __("Switch To Desk") }}</span>
					</button>
					<hr class="my-1 border-gray-100"> 
					<button
						@click="lockSession()"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-amber-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-amber-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
							/>
						</svg>
						<span>{{ __("Lock Screen") }}</span>
					</button>
					<!-- Cash Disbursement -->
					<button
						v-if="profilePrintOptions.allowCashExpense && shiftStore.hasOpenShift && canAccessShiftActions"
						@click="handleOpenCashDisbursement"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-amber-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-amber-500"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z"
							/>
						</svg>
						<span>{{ __("Cash Disbursement") }}</span>
					</button>
				</template>
				<template #additional-actions>
					<button
						v-if="canAccessShiftActions"
						@click="handleCloseShift()"
						class="w-full text-start px-4 py-2.5 text-sm text-gray-700 hover:bg-orange-50 flex items-center gap-3 transition-colors"
					>
						<svg
							class="w-5 h-5 text-orange-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
						<span>{{ __("Close Shift") }}</span>
					</button>
				</template>
			</POSHeader>

			<!-- Main Content: Responsive Layout -->
			<div
				v-if="shiftStore.hasOpenShift"
				class="flex-1 flex overflow-hidden relative"
				style="max-height: calc(100vh - 60px - var(--header-height, 60px))"
			>
				<!-- Icon-Only Management Slider - Always Visible -->
				<ManagementSlider
					:show-voucher="profilePrintOptions.voucherEnabled && shiftStore.hasOpenShift && canAccessShiftActions"
					:show-cash="profilePrintOptions.allowCashExpense && shiftStore.hasOpenShift && canAccessShiftActions"
					:voucher-balance="voucherBalance"
					@menu-clicked="handleManagementMenuClick"
				/>

				<!-- Main Content Container -->
				<div
					ref="containerRef"
					class="flex-1 flex flex-col lg:flex-row overflow-hidden relative"
				>
					<!-- Mobile Tab Navigation -->
					<div
						class="lg:hidden bg-white border-b border-gray-200 flex shadow-sm sticky top-0 z-[100]"
					>
						<button
							@click="handleTabSwitch('items')"
							:class="[
								'flex-1 px-3 py-3 text-sm font-semibold transition-[color,background-color,border-color] duration-100 relative touch-manipulation',
								uiStore.mobileActiveTab === 'items'
									? 'text-blue-600 border-b-3 border-blue-600 bg-blue-50'
									: 'text-gray-600 hover:text-gray-800 hover:bg-gray-50 active:bg-gray-100',
							]"
							:aria-label="__('View items')"
							:aria-selected="uiStore.mobileActiveTab === 'items'"
							role="tab"
						>
							<div class="flex items-center justify-center gap-1.5">
								<svg
									class="w-5 h-5"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"
									/>
								</svg>
								<span>{{ __("Items") }}</span>
							</div>
						</button>
						<button
							@click="handleTabSwitch('cart')"
							:class="[
								'flex-1 px-3 py-3 text-sm font-semibold transition-[color,background-color,border-color] duration-100 relative touch-manipulation',
								uiStore.mobileActiveTab === 'cart'
									? 'text-blue-600 border-b-3 border-blue-600 bg-blue-50'
									: 'text-gray-600 hover:text-gray-800 hover:bg-gray-50 active:bg-gray-100',
							]"
							:aria-label="__('View cart')"
							:aria-selected="uiStore.mobileActiveTab === 'cart'"
							role="tab"
						>
							<div class="flex items-center justify-center gap-1.5">
								<svg
									class="w-5 h-5"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z"
									/>
								</svg>
								<span>{{ __("Cart") }}</span>
								<span
									v-if="cartStore.itemCount > 0"
									class="bg-blue-600 text-white text-[10px] font-bold rounded-full min-w-[20px] h-5 px-1.5 flex items-center justify-center shadow-sm"
								>
									{{ cartStore.itemCount }}
								</span>
							</div>
						</button>
					</div>

					<!-- Left: Items Selector (Desktop) / Tab Content (Mobile) -->
					<keep-alive>
						<div
							v-if="uiStore.isDesktop || uiStore.mobileActiveTab === 'items'"
							:style="{
								width: uiStore.isDesktop ? uiStore.leftPanelWidth + 'px' : '100%',
							}"
							:class="[
								'flex flex-col bg-white overflow-hidden',
								uiStore.isDesktop ? 'flex-shrink-0' : 'flex-1',
							]"
							style="contain: layout style paint"
						>
							<ItemsSelector
								ref="itemsSelectorRef"
								:pos-profile="shiftStore.profileName"
								:cart-items="cartStore.invoiceItems"
								:currency="shiftStore.profileCurrency"
								@item-selected="handleItemSelected"
							/>
						</div>
					</keep-alive>

					<!-- Draggable Divider (Desktop Only) -->
					<div
						v-if="uiStore.isDesktop"
						ref="dividerRef"
						role="separator"
						aria-orientation="vertical"
						@pointerdown="startResize"
						class="w-1 bg-gray-200 hover:bg-blue-400 cursor-col-resize relative flex-shrink-0 transition-[background-color] duration-100 hidden lg:block"
						:class="{
							'bg-blue-500': uiStore.isResizing,
							'pointer-events-none opacity-0': uiStore.isAnyDialogOpen,
							'z-[1]': !uiStore.isAnyDialogOpen,
						}"
					>
						<div
							class="absolute inset-y-0 -left-2 -right-2"
							style="cursor: col-resize"
						></div>
						<div
							class="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-1 h-12 bg-gray-400 rounded-full"
							:class="{
								'bg-blue-600': uiStore.isResizing,
								'bg-blue-500': !uiStore.isResizing,
							}"
							style="transition: background-color 0.1s ease; opacity: 0.8"
						></div>
					</div>

					<!-- Right: Invoice Cart (Desktop) / Tab Content (Mobile) -->
					<keep-alive>
						<div
							v-if="uiStore.isDesktop || uiStore.mobileActiveTab === 'cart'"
							:class="[
								'flex flex-col bg-gray-50 overflow-hidden',
								uiStore.isDesktop ? 'flex-1' : 'flex-1',
							]"
							style="min-width: 300px; contain: layout style paint"
						>
							<InvoiceCart
								:items="cartStore.invoiceItems"
								:customer="cartStore.customer"
								:customer-address="cartStore.customerAddress"
								:customer-branches="cartStore.customerBranches"
								:customer-branch-title="cartStore.customerBranchTitle"
								:branch-locked="cartStore.isBranchLockedByQr"
								:subtotal="cartStore.subtotal"
								:tax-amount="cartStore.totalTax"
								:discount-amount="cartStore.totalDiscount"
								:grand-total="cartStore.grandTotal"
								:pos-profile="shiftStore.profileName"
								:currency="shiftStore.profileCurrency"
								:applied-offers="cartStore.appliedOffers"
								:warehouses="profileWarehouses"
								:hide-prices="hideDeliveryPrices"
								:show-customer-qr-scan="posSettingsStore.allowCustomerQrScan"
								:show-order-type="posSettingsStore.restaurantAllowOrderType"
								:order-type="cartStore.orderType"
								@update:order-type="cartStore.setOrderType"
								@update:customer-address="cartStore.setCustomerAddress"
								@update-quantity="cartStore.updateItemQuantity"
								@remove-item="
									(itemCode, uom) => cartStore.removeItem(itemCode, uom)
								"
								@select-customer="handleCustomerSelected"
								@create-customer="handleCreateCustomer"
								@edit-customer="handleEditCustomer"
								@scan-customer-qr="showCustomerQrScanner = true"
								@scan-customer-qr-raw="handleRawQrScanned"
								@proceed-to-payment="handleProceedToPayment"
								@clear-cart="handleClearCart"
								@save-draft="handleSaveDraft"
								@apply-coupon="uiStore.showCouponDialog = true"
								@show-offers="uiStore.showOffersDialog = true"
								@remove-offer="
									(offer) =>
										cartStore.removeOffer(
											offer,
											shiftStore.currentProfile,
											offersDialogRef.value
										)
								"
								@update-uom="cartStore.changeItemUOM"
								@edit-item="handleEditItem"
								@view-shift="uiStore.showOpenShiftDialog = true"
								@show-drafts="openDraftDialog"
								@show-history="openHistoryDialog"
								@show-return="openReturnDialog"
								@close-shift="handleCloseShift"
							/>
						</div>
					</keep-alive>

					<!-- Mobile Floating Cart Button -->
					<button
						v-if="
							!uiStore.isDesktop &&
							uiStore.mobileActiveTab === 'items' &&
							cartStore.itemCount > 0
						"
						@click="uiStore.setMobileTab('cart')"
						class="lg:hidden fixed bottom-20 end-4 bg-gradient-to-r from-blue-600 to-blue-700 text-white rounded-full p-4 shadow-2xl hover:shadow-3xl hover:from-blue-700 hover:to-blue-800 active:from-blue-800 active:to-blue-900 transition-[background,box-shadow,transform] duration-200 z-50 touch-manipulation active:scale-95 ring-4 ring-blue-100"
						:aria-label="__('View cart with {0} items', [cartStore.itemCount])"
					>
						<div class="relative">
							<svg
								class="w-7 h-7"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
								stroke-width="2.5"
							>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z"
								/>
							</svg>
							<span
								class="absolute -top-2 -end-2 bg-red-500 text-white text-xs font-bold rounded-full min-w-[22px] h-[22px] px-1 flex items-center justify-center shadow-lg animate-pulse"
							>
								{{ cartStore.itemCount }}
							</span>
						</div>
					</button>

					<!-- PWA Install Badge (Mobile Only) -->
					<InstallAppBadge />
				</div>
			</div>

			<!-- No Shift Placeholder -->
			<div
				v-else
				class="flex-1 flex items-center justify-center bg-gray-50"
				style="max-height: calc(100vh - 60px - var(--header-height, 60px))"
			>
				<div class="text-center">
					<div
						class="mx-auto flex items-center justify-center h-24 w-24 rounded-full bg-blue-100"
					>
						<svg
							class="h-12 w-12 text-blue-600"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
					</div>
					<h3 class="mt-4 text-lg font-medium text-gray-900">
						{{ __("Welcome to POS Next") }}
					</h3>
					<p class="mt-2 text-sm text-gray-500">
						{{ __("Please open a shift to start making sales") }}
					</p>
					<Button
						variant="solid"
						theme="blue"
						@click="uiStore.showOpenShiftDialog = true"
						class="mt-6"
					>
						{{ __("Open Shift") }}
					</Button>
				</div>
			</div>

			<!-- Payment Dialog -->
		<PaymentDialog
			v-model="uiStore.showPaymentDialog"
			:grand-total="cartStore.grandTotal"
			:subtotal="cartStore.subtotal"
			:pos-profile="shiftStore.profileName"
			:currency="shiftStore.profileCurrency"
			:is-offline="offlineStore.isOffline"
			:allow-partial-payment="posSettingsStore.allowPartialPayment"
			:allow-credit-sale="posSettingsStore.allowCreditSale"
			:allow-customer-credit-payment="posSettingsStore.allowCustomerCreditPayment"
			:allow-write-off="posSettingsStore.allowWriteOffChange"
			:write-off-limit="shiftStore.writeOffLimit"
			:customer="cartStore.customer"
			:company="shiftStore.profileCompany"
			:additional-discount="cartStore.additionalDiscount"
			:items="cartStore.invoiceItems"
			:tax-amount="cartStore.totalTax"
			:discount-amount="cartStore.totalDiscount"
			:target-doctype="cartStore.targetDoctype"
			:is-submitting="cartStore.isSubmitting"
			:show-order-type="posSettingsStore.restaurantAllowOrderType"
			:order-type="cartStore.orderType"
			@update:order-type="cartStore.setOrderType"
			@payment-completed="handlePaymentCompleted"
			@payment-updated="handleCustomerDisplayPaymentUpdated"
			@update-additional-discount="handleAdditionalDiscountUpdate"
		/>

			<!-- Customer Selection Dialog -->
			<CustomerDialog
				v-model="uiStore.showCustomerDialog"
				:pos-profile="shiftStore.profileName"
				@customer-selected="handleCustomerSelected"
			/>

			<!-- Shift Opening Dialog -->
			<ShiftOpeningDialog
				v-model="uiStore.showOpenShiftDialog"
				@shift-opened="handleShiftOpened"
			/>

			<!-- Shift Closing Dialog -->
			<ShiftClosingDialog
				v-model="uiStore.showCloseShiftDialog"
				:opening-shift="shiftStore.currentShift?.name"
				@shift-closed="handleShiftClosed"
			/>

			<!-- Draft Invoices Dialog -->
			<DraftInvoicesDialog
				v-model="uiStore.showDraftDialog"
				:currency="shiftStore.profileCurrency"
				:allow-print-draft-invoices="posSettingsStore.allowPrintDraftInvoices"
				@load-draft="handleLoadDraft"
				@drafts-updated="draftsStore.updateDraftsCount"
			/>

			<!-- Return Invoice Dialog -->
			<ReturnInvoiceDialog
				v-model="uiStore.showReturnDialog"
				:pos-profile="shiftStore.profileName"
				:pos-opening-shift="shiftStore.currentShift?.name"
				:currency="shiftStore.profileCurrency"
				@return-created="handleReturnCreated"
			/>

			<!-- Coupon Dialog -->
			<CouponDialog
				v-model="uiStore.showCouponDialog"
				:subtotal="cartStore.subtotal"
				:tax-amount="cartStore.totalTax"
				:grand-total="cartStore.grandTotal"
				:items="cartStore.invoiceItems"
				:pos-profile="shiftStore.profileName"
				:customer="cartStore.customer?.name || cartStore.customer"
				:company="shiftStore.profileCompany"
				:currency="shiftStore.profileCurrency"
				:applied-coupon="cartStore.appliedCoupon"
				@discount-applied="handleDiscountApplied"
				@discount-removed="handleDiscountRemoved"
			/>

			<!-- Offers Dialog -->
			<OffersDialog
				ref="offersDialogRef"
				v-model="uiStore.showOffersDialog"
				:subtotal="cartStore.subtotal"
				:items="cartStore.invoiceItems"
				:pos-profile="shiftStore.profileName"
				:customer="cartStore.customer?.name || cartStore.customer"
				:company="shiftStore.profileCompany"
				:currency="shiftStore.profileCurrency"
				:applied-offers="cartStore.appliedOffers"
				@apply-offer="handleApplyOffer"
				@remove-offer="
					(offer) =>
						cartStore.removeOffer(
							offer,
							shiftStore.currentProfile,
							offersDialogRef.value
						)
				"
			/>

			<!-- Batch/Serial Dialog -->
			<BatchSerialDialog
				v-model="uiStore.showBatchSerialDialog"
				:item="cartStore.pendingItem"
				:quantity="cartStore.pendingItemQty"
				:warehouse="shiftStore.profileWarehouse"
				:pos-profile="cartStore.posProfile"
				@batch-serial-selected="handleBatchSerialSelected"
			/>

			<!-- Generic Item Selection Dialog -->
			<ItemSelectionDialog
				v-model="uiStore.showItemSelectionDialog"
				:item="cartStore.pendingItem"
				:mode="cartStore.selectionMode"
				:pos-profile="shiftStore.profileName"
				:currency="shiftStore.profileCurrency"
				@option-selected="handleOptionSelected"
			/>

			<!-- Invoice History Dialog -->
			<InvoiceHistoryDialog
                :allow-a4="profilePrintOptions.allowA4"
				v-model="uiStore.showHistoryDialog"
				:pos-profile="shiftStore.profileName"
				:pos-opening-shift="shiftStore.currentShift?.name"
				:currency="shiftStore.profileCurrency"
				@view-invoice="handleViewInvoice"
				@print-invoice="handlePrintInvoice"
                @print-a4="(invoice) => handlePrintInvoice(invoice, 'a4')"
				@return-created="handleReturnCreated"
			/>

			<!-- Offline Invoices Dialog -->
			<OfflineInvoicesDialog
				v-model="uiStore.showOfflineInvoicesDialog"
				:is-offline="offlineStore.isOffline"
				:pending-invoices="offlineStore.pendingInvoicesList"
				:is-syncing="offlineStore.isSyncing"
				:currency="shiftStore.profileCurrency"
				@sync-all="handleSyncAll"
				@delete-invoice="handleDeleteOfflineInvoice"
				@edit-invoice="handleEditOfflineInvoice"
				@refresh="offlineStore.loadPendingInvoices"
			/>

			<!-- Create/Edit Customer Dialog -->
			<CreateCustomerDialog
				v-model="uiStore.showCreateCustomerDialog"
				:pos-profile="shiftStore.profileName"
				:initial-name="uiStore.initialCustomerName"
				:customer="editCustomer"
				@customer-created="handleCustomerCreated"
				@customer-updated="handleCustomerUpdated"
			/>

			<!-- Restaurant Modifiers Dialog -->
			<ModifierSelectionDialog
				v-model="showModifierDialog"
				:item="modifierDialogItem"
				:price-list="shiftStore.currentProfile?.selling_price_list || ''"
				@confirm="handleModifierConfirm"
			/>

			<!-- Delivery / Sales Order OTP Dialog -->
			<div
				v-if="showDeliveryOtpDialog"
				class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
			>
				<div class="w-full max-w-sm rounded-2xl bg-white p-5 shadow-xl space-y-4">
					<h3 class="text-base font-bold text-slate-900">{{ __("Delivery Order Verification (OTP)") }}</h3>
					<p class="text-xs text-slate-600">
						{{ __("Enter the WhatsApp verification code sent to {0}", [deliveryOtpMaskedMobile || __("the customer")]) }}
					</p>
					<p v-if="deliveryOtpError" class="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-center text-xs font-semibold text-red-700">
						{{ deliveryOtpError }}
					</p>
					<input
						v-model="deliveryOtpCode"
						type="text"
						inputmode="numeric"
						maxlength="8"
						:disabled="deliveryOtpSubmitting || deliveryOtpAttempts >= 3"
						class="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-center text-lg font-bold tracking-widest focus:border-blue-500 focus:outline-none disabled:bg-slate-100 disabled:cursor-not-allowed"
						:placeholder="__('OTP Code')"
						@keyup.enter="submitDeliveryOtp"
					/>
					<button
						v-if="deliveryOtpAttempts >= 3"
						type="button"
						class="w-full rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50 disabled:cursor-not-allowed"
						:disabled="deliveryOtpResending || deliveryOtpSubmitting"
						@click="resendDeliveryOtp"
					>
						{{ deliveryOtpResending ? __("Resending…") : __("Resend code") }}
					</button>
					<div class="flex justify-end gap-2">
						<button
							type="button"
							class="rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700"
							:disabled="deliveryOtpSubmitting || deliveryOtpResending"
							@click="showDeliveryOtpDialog = false"
						>
							{{ __("Cancel") }}
						</button>
						<button
							type="button"
							class="rounded-xl bg-blue-600 px-4 py-2 text-sm font-bold text-white hover:bg-blue-700 disabled:bg-slate-300 disabled:cursor-not-allowed"
							:disabled="!deliveryOtpCode.trim() || deliveryOtpSubmitting || deliveryOtpAttempts >= 3"
							@click="submitDeliveryOtp"
						>
							{{ deliveryOtpSubmitting ? __("Processing…") : __("Verify & Submit") }}
						</button>
					</div>
				</div>
			</div>

			<!-- Promotion Management -->
			<PromotionManagement
				v-model="showPromotionManagement"
				:pos-profile="shiftStore.profileName"
				:company="shiftStore.profileCompany"
				:currency="shiftStore.profileCurrency"
				@promotion-saved="handlePromotionSaved"
			/>

			<!-- POS Settings (الشاشة الأصلية؛ تضم الطباعة الصامتة وQZ Tray بقرار الجرد) -->
			<POSSettings
				v-model="showPOSSettings"
				:pos-profile="shiftStore.profileName"
			/>

			<!-- Stock Lookup Dialog (Products Menu) -->
			<WarehouseAvailabilityDialog
				v-model="showStockLookup"
				mode="search"
				:pos-profile="shiftStore.profileName"
				:company="shiftStore.profileCompany"
			/>

			<!-- Invoice Management -->
			<InvoiceManagement
				v-model="showInvoiceManagement"
				:pos-profile="shiftStore.profileName"
				:currency="shiftStore.profileCurrency"
				:draft-invoices="draftsStore.drafts"
				@view-invoice="handleViewInvoice"
				@print-invoice="handlePrintInvoice"
				@print-a4="(invoice) => handlePrintInvoice(invoice, 'a4')"
				@whatsapp-invoice="handleWhatsappInvoice"
				:allow-a4="profilePrintOptions.allowA4"
				:allow-whats-app="profilePrintOptions.allowWhatsApp"
				:show-order-status="posSettingsStore.enableOrderStatus"
				@load-draft="handleLoadDraftFromManagement"
				@delete-draft="handleDeleteDraft"
			/>

			<!-- Invoice Detail Dialog -->
			<InvoiceDetailDialog
				v-model="showInvoiceDetail"
				:invoice-name="selectedInvoiceForView"
				:pos-profile="shiftStore.profileName"
				:currency="shiftStore.profileCurrency"
				@print-invoice="handlePrintInvoice"
			/>

			<!-- Cash Disbursement Dialog -->
			<CashDisbursementDialog
				v-model:show="showCashDisbursement"
				:shift-name="shiftStore.currentShift?.name || ''"
				:pos-profile="shiftStore.profileName || ''"
				:company="shiftStore.profileCompany || ''"
				:currency="shiftStore.profileCurrency"
				:cash-limit="profilePrintOptions.cashExpenseLimit"
				@disbursed="onCashDisbursed"
			/>

			<!-- Prepaid Voucher Redemption (no tax invoice) -->
			<VoucherRedeemDialog
				v-model="showVoucherRedeem"
				:pos-profile="shiftStore.profileName || ''"
				:opening-shift="shiftStore.currentShift?.name || ''"
				:customer="cartStore.customer"
				:initial-address="cartStore.customerAddress"
				:branch-locked="cartStore.isBranchLockedByQr"
				:locked-branch-title="cartStore.customerBranchTitle"
				@redeemed="onVoucherRedeemed"
			/>

			<!-- Customer QR Scanner Dialog -->
			<CustomerQrScanDialog
				v-model="showCustomerQrScanner"
				:pos-profile="shiftStore.profileName || ''"
				@scan-success="handleCustomerQrSuccess"
			/>

			<!-- Customer Ordered Items (self-contained customer search) -->
			<CustomerOrdersDialog
				v-model="showCustomerOrders"
				:pos-profile="shiftStore.profileName || ''"
			/>

			<!-- Clear Cart Confirmation Dialog -->
			<Dialog
				v-model="uiStore.showClearCartDialog"
				:options="{ title: __('Clear Cart?'), size: 'xs' }"
			>
				<template #body-content>
					<div class="py-3">
						<p class="text-sm text-gray-600">
							{{ __("Remove all {0} items from cart?", [cartStore.itemCount]) }}
						</p>
					</div>
				</template>
				<template #actions>
					<div class="flex gap-2 w-full">
						<Button
							class="flex-1"
							variant="subtle"
							@click="uiStore.showClearCartDialog = false"
						>
							{{ __("Cancel") }}
						</Button>
						<Button
							class="flex-1"
							variant="solid"
							theme="red"
							@click="confirmClearCart"
						>
							{{ __("Clear All") }}
						</Button>
					</div>
				</template>
			</Dialog>

			<!-- Logout Confirmation Dialog -->
			<Dialog
				v-model="uiStore.showLogoutDialog"
				:options="{ title: __('Sign Out Confirmation'), size: 'md' }"
				:dismissable="!session.logout.loading"
			>
				<template #body-content>
					<!-- WITH SHIFT OPEN -->
					<div v-if="shiftStore.hasOpenShift" class="px-4 py-5">
						<div class="text-center mb-6">
							<div
								class="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-gradient-to-br from-red-100 to-red-200 shadow-md mb-4"
							>
								<svg
									class="h-8 w-8 text-red-600"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
									/>
								</svg>
							</div>
							<h3 class="text-lg font-bold text-red-600 mb-2">
								{{ __("Your Shift is Still Open!") }}
							</h3>
							<p class="text-sm text-gray-600 max-w-sm mx-auto">
								{{
									__("Close your shift first to save all transactions properly")
								}}
							</p>
						</div>

						<!-- Action Buttons -->
						<div class="space-y-3 max-w-md mx-auto">
							<!-- Recommended Action - BLUE -->
							<button
								@click="logoutWithCloseShift"
								:disabled="session.logout.loading"
								class="w-full flex items-center justify-center px-5 py-4 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white font-semibold rounded-lg shadow-lg hover:shadow-blue-500/30 transition-[background,box-shadow,opacity,transform] duration-200 disabled:opacity-50 disabled:cursor-not-allowed transform hover:scale-[1.02] active:scale-[0.98]"
							>
								<svg
									class="w-5 h-5 me-2"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z"
									/>
								</svg>
								{{ __("Close Shift & Sign Out") }}
							</button>

							<!-- Alternative Actions -->
							<div class="grid grid-cols-2 gap-2">
								<button
									@click="confirmLogout"
									:disabled="session.logout.loading"
									class="px-4 py-3 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white font-semibold text-sm rounded-lg shadow-md hover:shadow-red-500/30 transition-[background,box-shadow,opacity] duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
								>
									{{ __("Skip & Sign Out") }}
								</button>
								<button
									@click="uiStore.showLogoutDialog = false"
									:disabled="session.logout.loading"
									class="px-4 py-3 bg-white hover:bg-gray-50 text-gray-700 font-semibold text-sm rounded-lg transition-[background-color,border-color,opacity] duration-200 disabled:opacity-50 disabled:cursor-not-allowed border border-gray-300 hover:border-gray-400"
								>
									{{ __("Cancel") }}
								</button>
							</div>
						</div>
					</div>

					<!-- WITHOUT SHIFT (Simple confirmation) -->
					<div v-else class="px-4 py-5">
						<div class="text-center mb-6">
							<div
								class="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-gradient-to-br from-red-100 to-red-200 shadow-md mb-4"
							>
								<svg
									class="h-8 w-8 text-red-600"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"
									/>
								</svg>
							</div>
							<h3 class="text-lg font-bold text-red-600 mb-2">
								{{ __("Sign Out?") }}
							</h3>
							<p class="text-sm text-gray-600">
								{{ __("You will be logged out of POS Next") }}
							</p>
						</div>

						<div class="grid grid-cols-2 gap-3 max-w-sm mx-auto">
							<button
								@click="uiStore.showLogoutDialog = false"
								:disabled="session.logout.loading"
								class="px-5 py-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg shadow-md hover:shadow-blue-500/30 transition-[background-color,box-shadow,opacity,transform] duration-200 disabled:opacity-50 transform hover:scale-[1.02] active:scale-[0.98]"
							>
								{{ __("Cancel") }}
							</button>
							<button
								@click="confirmLogout"
								:disabled="session.logout.loading"
								class="px-5 py-4 bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 text-white font-semibold rounded-lg shadow-lg hover:shadow-red-500/30 transition-[background,box-shadow,opacity,transform] duration-200 disabled:opacity-50 disabled:cursor-not-allowed transform hover:scale-[1.02] active:scale-[0.98]"
							>
								<span v-if="!session.logout.loading">{{ __("Sign Out") }}</span>
								<span v-else class="flex items-center justify-center">
									<svg
										class="animate-spin h-5 w-5 me-2"
										fill="none"
										viewBox="0 0 24 24"
									>
										<circle
											class="opacity-25"
											cx="12"
											cy="12"
											r="10"
											stroke="currentColor"
											stroke-width="4"
										></circle>
										<path
											class="opacity-75"
											fill="currentColor"
											d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
										></path>
									</svg>
									{{ __("Signing Out...") }}
								</span>
							</button>
						</div>
					</div>
				</template>
			</Dialog>

			<!-- Success Dialog -->
			<Dialog
				v-model="uiStore.showSuccessDialog"
				:options="{ title: __('Invoice Created Successfully'), size: 'md' }"
			>
				<template #body-content>
					<div class="text-center py-6">
						<div
							class="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-green-100"
						>
							<svg
								class="h-6 w-6 text-green-600"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
							>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M5 13l4 4L19 7"
								/>
							</svg>
						</div>
						<h3 class="mt-4 text-lg font-medium text-gray-900">
							{{
								__("Invoice {0} created successfully!", [uiStore.lastInvoiceName])
							}}
						</h3>
						<p class="mt-2 text-sm text-gray-500">
							{{ __("Paid: {0}", [formatCurrency(uiStore.lastPaidAmount)]) }}
						</p>
					</div>
				</template>
				<template #actions>
					<div class="flex gap-2">
						<Button variant="subtle" @click="uiStore.showSuccessDialog = false">
							{{ __("Close") }}
						</Button>
						<Button v-if="profilePrintOptions.allowA4" variant="subtle" @click="handlePrintInvoice({ name: uiStore.lastInvoiceName, doctype: uiStore.lastInvoiceDoctype }, 'a4')">
							{{ __("Print A4") }}
						</Button>
						<Button
							variant="solid"
							theme="blue"
							@click="
								() => {
									handlePrintInvoice({ name: uiStore.lastInvoiceName, doctype: uiStore.lastInvoiceDoctype });
									uiStore.showSuccessDialog = false;
								}
							"
						>
							{{ __("Print Invoice") }}
						</Button>
					</div>
				</template>
			</Dialog>

			<!-- Error Dialog -->
			<Dialog
				v-model="uiStore.showErrorDialog"
				:options="{ title: uiStore.errorDialogTitle || __('Error'), size: 'md' }"
			>
				<template #body-content>
					<div class="py-3">
						<p class="text-sm text-gray-700 whitespace-pre-line">
							{{ uiStore.errorDialogMessage || __("An unexpected error occurred.") }}
						</p>
						<div
							v-if="uiStore.errorDetails"
							class="mt-3 pt-3 border-t border-gray-200"
						>
							<p class="text-xs text-gray-500">{{ uiStore.errorDetails }}</p>
						</div>
					</div>
				</template>
				<template #actions>
					<div class="flex justify-between items-center w-full">
						<Button
							v-if="
								uiStore.errorRetryAction === 'sync' &&
								uiStore.errorRetryActionData?.failedInvoiceId
							"
							variant="outline"
							theme="red"
							@click="handleDeleteFailedInvoice"
						>
							{{ __("Delete Invoice") }}
						</Button>
						<div v-else></div>
						<div class="flex gap-2">
							<Button variant="subtle" @click="uiStore.clearError()">
								{{ __("Close") }}
							</Button>
							<Button
								v-if="uiStore.errorRetryAction"
								variant="solid"
								@click="handleErrorRetry"
							>
								{{ __("Try Again") }}
							</Button>
						</div>
					</div>
				</template>
			</Dialog>

			<!-- Clear Cache Overlay -->
			<ClearCacheOverlay
				ref="clearCacheOverlayRef"
				:show="showClearCacheDialog"
				@cancel="showClearCacheDialog = false"
				@confirm="confirmClearCache"
			/>

			<!-- Footer -->
			<POSFooter />
		</template>

		<!-- Session Lock Screen (outside v-if/v-else so it renders even during loading) -->
		<SessionLockScreen />
	</div>
</template>

<script>
// Module-scoped init guard — prevents redundant heavy initialization
// when component remounts due to translationVersion changes.
// Tracks the profile+shift key so a user/shift change correctly re-initializes.
let _initializedKey = null
let _posInitPromise = null
</script>

<script setup>
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref, watch } from "vue";
import { syncPendingOfflineCustomers, resolveOfflineCustomerId } from "@/utils/offline/customerQueue";
import ShiftOpeningDialog from "@/components/ShiftOpeningDialog.vue";
import ClearCacheOverlay from "@/components/common/ClearCacheOverlay.vue";
import SessionLockScreen from "@/components/common/SessionLockScreen.vue";
import LoadingSpinner from "@/components/common/LoadingSpinner.vue";
import POSFooter from "@/components/common/POSFooter.vue";
import ManagementSlider from "@/components/pos/ManagementSlider.vue";
import POSHeader from "@/components/pos/POSHeader.vue";
import CustomerDialog from "@/components/sale/CustomerDialog.vue";
import InvoiceCart from "@/components/sale/InvoiceCart.vue";
import ItemSelectionDialog from "@/components/sale/ItemSelectionDialog.vue";
import ItemsSelector from "@/components/sale/ItemsSelector.vue";
import PaymentDialog from "@/components/sale/PaymentDialog.vue";

// Lazy-load secondary/management dialogs to keep initial POS bundle small and fast
const ShiftClosingDialog = defineAsyncComponent(() => import("@/components/ShiftClosingDialog.vue"));
const BatchSerialDialog = defineAsyncComponent(() => import("@/components/sale/BatchSerialDialog.vue"));
const CouponDialog = defineAsyncComponent(() => import("@/components/sale/CouponDialog.vue"));
const CreateCustomerDialog = defineAsyncComponent(() => import("@/components/sale/CreateCustomerDialog.vue"));
const CustomerQrScanDialog = defineAsyncComponent(() => import("@/components/customer/CustomerQrScanDialog.vue"));
const CustomerOrdersDialog = defineAsyncComponent(() => import("@/components/customer/CustomerOrdersDialog.vue"));
const DraftInvoicesDialog = defineAsyncComponent(() => import("@/components/sale/DraftInvoicesDialog.vue"));
const InvoiceHistoryDialog = defineAsyncComponent(() => import("@/components/sale/InvoiceHistoryDialog.vue"));
const ModifierSelectionDialog = defineAsyncComponent(() => import("@/components/sale/ModifierSelectionDialog.vue"));
const OffersDialog = defineAsyncComponent(() => import("@/components/sale/OffersDialog.vue"));
const OfflineInvoicesDialog = defineAsyncComponent(() => import("@/components/sale/OfflineInvoicesDialog.vue"));
const PromotionManagement = defineAsyncComponent(() => import("@/components/sale/PromotionManagement.vue"));
const ReturnInvoiceDialog = defineAsyncComponent(() => import("@/components/sale/ReturnInvoiceDialog.vue"));
const WarehouseAvailabilityDialog = defineAsyncComponent(() => import("@/components/sale/WarehouseAvailabilityDialog.vue"));
const POSSettings = defineAsyncComponent(() => import("@/components/settings/POSSettings.vue"));
const InvoiceManagement = defineAsyncComponent(() => import("@/components/invoices/InvoiceManagement.vue"));
const InvoiceDetailDialog = defineAsyncComponent(() => import("@/components/invoices/InvoiceDetailDialog.vue"));
const CashDisbursementDialog = defineAsyncComponent(() => import("@/components/cash/CashDisbursementDialog.vue"));
const VoucherRedeemDialog = defineAsyncComponent(() => import("@/components/voucher/VoucherRedeemDialog.vue"));

import { useRealtimeStock } from "@/composables/useRealtimeStock";
import { useSessionLock } from "@/composables/useSessionLock";
import { usePOSEvents } from "@/composables/usePOSEvents";
import { useLocale } from "@/composables/useLocale";
import { session } from "@/data/session";
import { useUserData } from "@/data/user";
import { parseError } from "@/utils/errorHandler";
import { cleanupUserSession } from "@/utils/sessionCleanup";
import { offlineWorker } from "@/utils/offline/workerClient";
import { printInvoice, printInvoiceByName, printOfflineReceipt, printWithSilentFallback } from "@/utils/printInvoice";
import { printKitchenTickets } from "@/utils/printKitchen";
import { qzConnected, connect as qzConnect, disconnect as qzDisconnect } from "@/utils/qzTray";

import { Button, Dialog, createResource } from "frappe-ui";
import { call } from "@/utils/apiWrapper";
import { useToast } from "@/composables/useToast";

import { useCustomerSearchStore } from "@/stores/customerSearch";
import { useItemSearchStore } from "@/stores/itemSearch";
import { useStockStore } from "@/stores/stock";
// Pinia Stores
import { usePOSCartStore } from "@/stores/posCart";
import { usePOSDraftsStore } from "@/stores/posDrafts";
import { usePOSSettingsStore } from "@/stores/posSettings";
import { useCustomerDisplayStore } from "@/stores/customerDisplay";
import { usePOSShiftStore } from "@/stores/posShift";
import { usePOSSyncStore } from "@/stores/posSync";
import { usePOSUIStore } from "@/stores/posUI";
import { useBootstrapStore } from "@/stores/bootstrap";
import { logger } from "@/utils/logger";
import { shouldValidateItemStock } from "@/utils/stockValidator";

// Initialize stores
const cartStore = usePOSCartStore();
const shiftStore = usePOSShiftStore();
const uiStore = usePOSUIStore();
const offlineStore = usePOSSyncStore();
const draftsStore = usePOSDraftsStore();
const posSettingsStore = usePOSSettingsStore();
const itemStore = useItemSearchStore();
const stockStore = useStockStore();
const customerSearchStore = useCustomerSearchStore();
const bootstrapStore = useBootstrapStore();
const customerDisplayStore = useCustomerDisplayStore();
let customerDisplayAutoOpenAttempted = false;
let cartRecoveryInitialized = false;
let cartRecoveryRestoring = false;
let cartRecoveryProfile = null;
let cartRecoveryVerificationTimer = null;
const CART_RECOVERY_PREFIX = "posnext_active_cart_recovery_v1";

function cartRecoveryKey(profile = shiftStore.profileName) {
	return `${CART_RECOVERY_PREFIX}:${String(profile || "default")}`;
}

function discardActiveCartRecovery(profile = shiftStore.profileName) {
	if (cartRecoveryVerificationTimer) {
		window.clearTimeout(cartRecoveryVerificationTimer);
		cartRecoveryVerificationTimer = null;
	}
	if (!profile || typeof sessionStorage === "undefined") return;
	try {
		sessionStorage.removeItem(cartRecoveryKey(profile));
	} catch (error) {
		log.warn("Could not discard active cart recovery:", error);
	}
}

function saveActiveCartRecovery() {
	if (cartRecoveryRestoring || typeof sessionStorage === "undefined") return;
	const profile = shiftStore.profileName || cartStore.posProfile;
	if (!profile) return;
	try {
		if (!cartStore.invoiceItems?.length) {
			return;
		}
		const rawCustomer = cartStore.customer || null;
		const snapshot = {
			profile,
			saved_at: Date.now(),
			items: JSON.parse(JSON.stringify(cartStore.invoiceItems)),
			customer: rawCustomer ? JSON.parse(JSON.stringify(rawCustomer)) : null,
			customer_address: cartStore.customerAddress || null,
			customer_branch_title: cartStore.customerBranchTitle || "",
			branch_locked: Boolean(cartStore.isBranchLockedByQr),
			additional_discount: Number(cartStore.additionalDiscount || 0),
		};
		sessionStorage.setItem(cartRecoveryKey(profile), JSON.stringify(snapshot));
	} catch (error) {
		log.warn("Could not save active POS cart recovery:", error);
	}
}

async function restoreActiveCartRecovery(profile, { verify = false } = {}) {
	if (!profile || typeof sessionStorage === "undefined" || cartRecoveryRestoring) return false;
	if (cartRecoveryInitialized && !verify && cartRecoveryProfile === profile) return false;
	cartRecoveryRestoring = true;
	let restored = false;
	try {
		const raw = sessionStorage.getItem(cartRecoveryKey(profile));
		if (!raw) return false;
		const snapshot = JSON.parse(raw);
		const age = Date.now() - Number(snapshot?.saved_at || 0);
		if (
			snapshot?.profile !== profile || age < 0 || age > 2 * 60 * 60 * 1000 ||
			!Array.isArray(snapshot.items) || !snapshot.items.length
		) {
			sessionStorage.removeItem(cartRecoveryKey(profile));
			return false;
		}
		if (cartStore.invoiceItems?.length) return false;

		cartStore.invoiceItems = JSON.parse(JSON.stringify(snapshot.items));
		cartStore.additionalDiscount = Number(snapshot.additional_discount || 0);
		cartStore.invoiceItems.forEach((item) => cartStore.recalculateItem(item));
		cartStore.rebuildIncrementalCache();
		restored = cartStore.invoiceItems.length > 0;
		if (!restored) return false;

		if (snapshot.customer) {
			try {
				await cartStore.setCustomer(snapshot.customer, {
					branchAddress: snapshot.customer_address || null,
					branchTitle: snapshot.customer_branch_title || "",
					lockBranch: Boolean(snapshot.branch_locked),
				});
				await customerDisplayStore.refreshCustomerFinancials(snapshot.customer);
			} catch (error) {
				log.warn("Recovered cart; customer refresh failed:", error);
			}
		}
		log.info("Recovered unfinished POS transaction", { profile, items: cartStore.invoiceItems.length });
		return true;
	} catch (error) {
		log.warn("Active cart recovery failed; stored snapshot retained:", error);
		return false;
	} finally {
		cartRecoveryRestoring = false;
		cartRecoveryInitialized = true;
		cartRecoveryProfile = profile;
		if (restored) saveActiveCartRecovery();
	}
}

function verifyActiveCartRecoveryAfterInit(profile) {
	if (cartRecoveryVerificationTimer) window.clearTimeout(cartRecoveryVerificationTimer);
	cartRecoveryVerificationTimer = window.setTimeout(async () => {
		cartRecoveryVerificationTimer = null;
		if (shiftStore.profileName !== profile || cartStore.invoiceItems?.length) return;
		try {
			if (sessionStorage.getItem(cartRecoveryKey(profile))) {
				await restoreActiveCartRecovery(profile, { verify: true });
			}
		} catch (error) {
			log.warn("Delayed cart recovery verification failed:", error);
		}
	}, 950);
}

function flushActiveCartRecoveryBeforeUnload() {
	saveActiveCartRecovery();
}
if (typeof window !== "undefined") {
	window.addEventListener("pagehide", flushActiveCartRecoveryBeforeUnload);
}

function handleCustomerDisplayPaymentUpdated(paymentData) {
	customerDisplayStore.setPayment(paymentData);
}

// Note: settingsStore is an alias to posSettingsStore (same Pinia store singleton)
const settingsStore = posSettingsStore;

watch(
	() => [shiftStore.profileName, posSettingsStore.isLoaded, posSettingsStore.settings.customer_display_enabled],
	async ([profile, loaded]) => {
		if (!profile || !loaded) return;
		if (Number(posSettingsStore.settings.customer_display_enabled || 0) === 1) {
			const ready = await customerDisplayStore.initialize(profile);
			if (ready && !customerDisplayAutoOpenAttempted) {
				customerDisplayAutoOpenAttempted = true;
				setTimeout(async () => {
					const displayWindow = await customerDisplayStore.openDisplayWindow({ preferSecondary: true });
					if (displayWindow) {
						try { displayWindow.blur(); window.focus(); } catch (_) {}
					}
				}, 250);
			}
		} else {
			customerDisplayStore.stop();
		}
	},
	{ immediate: true }
);

watch(
	() => JSON.stringify({
		items: (cartStore.invoiceItems || []).map((item) => ({
			item_code: item.item_code,
			uom: item.uom || item.stock_uom,
			quantity: item.quantity ?? item.qty,
			rate: item.rate,
			price_list_rate: item.price_list_rate,
			discount_amount: item.discount_amount,
			discount_percentage: item.discount_percentage,
		})),
		customer: cartStore.customer?.name || cartStore.customer?.customer || cartStore.customer || null,
		additional_discount: Number(cartStore.additionalDiscount || 0),
	}),
	() => saveActiveCartRecovery(),
	{ flush: "sync" }
);

watch(
	() => {
		const customer = cartStore.customer || null;
		return JSON.stringify({
			items: (cartStore.invoiceItems || []).map((item) => ({
				item_code: item.item_code || "",
				item_name: item.item_name || "",
				barcode: item.barcode || item.item_barcode || "",
				image: item.image || item.item_image || item.website_image || "",
				qty: Number(item.quantity ?? item.qty ?? 0),
				rate: Number(item.rate ?? 0),
				price_list_rate: Number(item.price_list_rate ?? 0),
				amount: Number(item.amount ?? 0),
				discount_amount: Number(item.discount_amount ?? 0),
				discount_percentage: Number(item.discount_percentage ?? 0),
			})),
			customer: customer
				? {
					name: customer.name || customer.customer || customer.customer_name || String(customer),
					customer_name: customer.customer_name || customer.full_name || "",
					loyalty_points: Number(customer.loyalty_points ?? customer.available_loyalty_points ?? customer.points ?? 0),
					credit: Number(customer.customer_credit ?? customer.credit_balance ?? customer.available_credit ?? 0),
				}
				: null,
			subtotal: Number(cartStore.subtotal || 0),
			discount: Number(cartStore.totalDiscount || 0),
			grand_total: Number(cartStore.grandTotal || 0),
		});
	},
	() => {
		if (!customerDisplayStore.initialized || !customerDisplayStore.isEnabled) return;
		customerDisplayStore.scheduleCartSync();
	},
	{ flush: "post" }
);

// Real-time stock updates
const { onStockUpdate } = useRealtimeStock();

// Session lock (inactivity + tab-refocus)
const { lock: lockSession, configure: configureSessionLock, startActivityTracking, stopActivityTracking } = useSessionLock();

// POS Events system
const {
	onWarehouseChanged,
	onPricingChanged,
	onStockPolicyChanged,
	onSettingsChanged,
	onSalesOperationsChanged,
} = usePOSEvents();

// Initialize toast
const { showSuccess, showError, showWarning } = useToast();

// Initialize logger
const log = logger.create("POSSale");

// User data composable
const { userName, userImage } = useUserData();

// Locale composable for RTL support
const { isRTL } = useLocale();

// Component refs
const itemsSelectorRef = ref(null);
const offersDialogRef = ref(null);
const containerRef = ref(null);
const dividerRef = ref(null);
const pendingPaymentAfterCustomer = ref(false);
const logoutAfterClose = ref(false);
const editCustomer = ref(null); // Customer being edited (null for create mode)
const showClearCacheDialog = ref(false);
const clearCacheOverlayRef = ref(null);

// Debounce timer for offer reapplication
const offerReapplyTimer = ref(null);

// Performance: Cache previous cart state to avoid unnecessary reapplications
let previousCartHash = "";

// Helper function to compute cart hash
function computeCartHash() {
	return cartStore.invoiceItems
		.map(
			(i) =>
				`${i.item_code}-${i.quantity}-${i.rate}-${i.discount_percentage || 0}-${
					i.discount_amount || 0
				}-${i.uom || ""}-${i.warehouse || ""}`
		)
		.join("|");
}

// Promotion dialog
const showPromotionManagement = ref(false);

// Settings dialog
const showPOSSettings = ref(false);
// Print options are resolved per active branch, not from global POS Settings.
const profilePrintOptions = ref({ allowA4: false, allowWhatsApp: false, allowCashExpense: false, cashExpenseLimit: 0 });
watch(() => shiftStore.profileName, async (profileName) => {
	profilePrintOptions.value = { allowA4: false, allowWhatsApp: false, allowCashExpense: false, cashExpenseLimit: 0 };
	if (!profileName) return;
	try {
		const profile = await call("frappe.client.get", { doctype: "POS Profile", name: profileName });
		if (shiftStore.profileName !== profileName) return;
		profilePrintOptions.value = {
			allowA4: Boolean(profile?.mu_a4_print_format),
			allowWhatsApp: Boolean(Number(profile?.mu_allow_whatsapp_invoice)),
            allowCashExpense: Boolean(Number(profile?.mu_allow_cash_expense)) && Boolean(profile?.mu_cash_expense_account),
            cashExpenseLimit: Number(profile?.mu_cash_expense_limit) || 0,
            voucherEnabled: Boolean(Number(settingsStore.settings?.mu_voucher_enabled ?? profile?.mu_voucher_enabled)),
		};
	} catch (error) {
		log.warn("Cannot load branch print options", error);
	}
}, { immediate: true });

// Cash Disbursement dialog
const showCashDisbursement = ref(false);
const showVoucherRedeem = ref(false);
const showCustomerOrders = ref(false);
const showCustomerQrScanner = ref(false);
const showModifierDialog = ref(false);
const modifierDialogItem = ref(null);
const itemsWithModifiers = ref(new Set());
const showDeliveryOtpDialog = ref(false);
const deliveryOtpCode = ref("");
const deliveryOtpMaskedMobile = ref("");
const pendingOtpPaymentData = ref(null);
const deliveryOtpError = ref("");
const deliveryOtpAttempts = ref(0);
const deliveryOtpSubmitting = ref(false);
const deliveryOtpResending = ref(false);

const hideDeliveryPrices = computed(
	() => Boolean(Number(posSettingsStore.settings?.mu_hide_delivery_prices)) && cartStore.targetDoctype === "Sales Order"
);

function isOtpExhaustedMessage(msg) {
	const text = String(msg || "").toLowerCase();
	return (
		text.includes("remaining attempts: 0") ||
		text.includes("المحاولات المتبقية: 0") ||
		text.includes("maximum attempts") ||
		text.includes("تجاوز") ||
		text.includes("expired") ||
		text.includes("انتهت صلاحية")
	);
}

async function submitDeliveryOtp() {
	if (!deliveryOtpCode.value.trim() || !pendingOtpPaymentData.value || deliveryOtpSubmitting.value || deliveryOtpAttempts.value >= 3) return;
	const code = deliveryOtpCode.value.trim();
	const payload = { ...pendingOtpPaymentData.value, otp_code: code };
	deliveryOtpSubmitting.value = true;
	deliveryOtpError.value = "";
	try {
		await handlePaymentCompleted(payload);
	} finally {
		deliveryOtpSubmitting.value = false;
	}
}

async function resendDeliveryOtp() {
	if (deliveryOtpResending.value) return;
	deliveryOtpResending.value = true;
	deliveryOtpError.value = "";
	deliveryOtpCode.value = "";
	try {
		const res = await cartStore.submitInvoice({});
		if (res?.otp_required) {
			deliveryOtpAttempts.value = 0;
			deliveryOtpMaskedMobile.value = res.masked_mobile || deliveryOtpMaskedMobile.value;
			showSuccess(
				deliveryOtpMaskedMobile.value
					? __("A verification code was sent to {0}", [deliveryOtpMaskedMobile.value])
					: __("A new verification code was sent")
			);
		}
	} catch (err) {
		const ctx = parseError(err);
		deliveryOtpError.value = ctx.message || __("Could not resend the code");
	} finally {
		deliveryOtpResending.value = false;
	}
}

watch(
	() => Boolean(Number(settingsStore.settings?.mu_enable_restaurant_mode)),
	async (enabled) => {
		if (!enabled) {
			itemsWithModifiers.value = new Set();
			return;
		}
		try {
			const res = await call("pos_next.api.modifiers.get_items_with_modifiers");
			itemsWithModifiers.value = new Set(Array.isArray(res) ? res : []);
		} catch (e) {
			log.debug("Failed to load items with modifiers", e);
		}
	},
	{ immediate: true }
);

function handleModifierConfirm({ item, modifierSummary, itemNote, paidModifiers }) {
	try {
		cartStore.addItem(
			{
				...item,
				modifier_summary: modifierSummary || "",
				item_note: itemNote || "",
			},
			1,
			false,
			shiftStore.currentProfile
		);
		for (const mod of paidModifiers || []) {
			cartStore.addItem(
				{
					item_code: mod.item_code,
					item_name: `+ ${mod.label}`,
					rate: mod.price,
					price_list_rate: mod.price,
					uom: "Nos",
					stock_uom: "Nos",
					modifier_parent: item.item_code,
				},
				1,
				false,
				shiftStore.currentProfile
			);
		}
	} catch (error) {
		uiStore.showError(__("Insufficient Stock"), error.message, __("Item: {0}", [item.item_code]));
	}
}

let suppressAutoVoucherWatch = false;

async function handleCustomerQrSuccess(data) {
	if (!data || !data.customer) return;

	// Set Customer and lock scanned Branch atomically before opening any dialog
	suppressAutoVoucherWatch = true;
	try {
		await cartStore.setCustomer(data.customer, {
			branchAddress: data.branch || null,
			branchTitle: data.branch_title || "",
			lockBranch: Boolean(data.branch),
		});
	} finally {
		suppressAutoVoucherWatch = false;
	}

	await customerDisplayStore.refreshCustomerFinancials(data.customer);
	customerDisplayStore.syncCartNow();

	const voucherBal = Number(data.voucher_balance ?? 0);
	const hasBranchVouchers = Boolean(data.has_branch_vouchers);
	voucherBalance.value = voucherBal;

	// Smart routing: Vouchers vs Credit / Gas Mode
	if (voucherBal > 0 || hasBranchVouchers) {
		showVoucherRedeem.value = true;
	} else if (posSettingsStore.enableGasMode) {
		// Gas Mode active: route to Sales Order (Credit)
		cartStore.setTargetDoctype("Sales Order");
		showSuccess(
			__("{0} ({1}) selected - Sales Order mode active", [
				data.customer.customer_name || data.customer.name,
				data.branch_title || data.branch || __("Main"),
			])
		);
	} else {
		showSuccess(
			__("{0} selected", [data.customer.customer_name || data.customer.name])
		);
	}
}

async function handleRawQrScanned(rawText) {
	try {
		const res = await call("pos_next.operations.customer_branches.resolve_customer_qr", {
			qr_text: rawText,
			pos_profile: shiftStore.profileName || "",
		});
		const data = res && (res.message ?? res);
		if (data && data.success && data.customer) {
			await handleCustomerQrSuccess(data);
		} else {
			showError(data?.error || __("Failed to resolve customer"));
		}
	} catch (e) {
		showError(e?.messages?.[0] || e?.message || __("Failed to resolve customer"));
	}
}

// Prepaid voucher balance for the currently selected customer (header badge + alert)
const voucherBalance = ref(0);
async function refreshVoucherBalance(announce = false) {
	if (suppressAutoVoucherWatch) return;
	const customerId = cartStore.customer?.name || cartStore.customer;
	if (!customerId) {
		voucherBalance.value = 0;
		return;
	}
	try {
		const res = await call("pos_next.api.voucher.get_voucher_balance", {
			customer: customerId,
			pos_profile: shiftStore.profileName,
			branch: cartStore.customerAddress || undefined,
		});
		const bal = Number((res && (res.message ?? res))?.balance ?? 0);
		voucherBalance.value = bal;
		// When a customer who owns vouchers is selected, open the redeem dialog
		// automatically (it has a Cancel button if they'd rather buy other items).
		if (announce && bal > 0) {
			showVoucherRedeem.value = true;
		}
	} catch (e) {
		voucherBalance.value = 0;
	}
}
// Announce on customer change; refresh (silently) when the profile toggles vouchers.
watch(() => cartStore.customer?.name || cartStore.customer, () => refreshVoucherBalance(true));
watch(() => profilePrintOptions.value.voucherEnabled, () => refreshVoucherBalance(false));
function onVoucherRedeemed(data) {
	voucherBalance.value = Number(data?.balance ?? voucherBalance.value);
	// After a successful redemption, return the POS to the default customer.
	try {
		cartStore.setDefaultCustomer?.();
	} catch (e) {
		/* non-fatal */
	}
}

// Stock Lookup dialog (Products menu)
const showStockLookup = ref(false);

// Invoice Management dialog
const showInvoiceManagement = ref(false);

// Invoice Detail dialog
const showInvoiceDetail = ref(false);
const selectedInvoiceForView = ref(null);

// Invoice history data (used by InvoiceManagement component)

// Stock sync status
const isStockSyncActive = ref(false);

// Warehouses state and resource
const warehousesList = ref([]);

const warehousesResource = createResource({
	url: "pos_next.api.pos_profile.get_warehouses",
	makeParams() {
		return {
			pos_profile: shiftStore.profileName,
		};
	},
	auto: false,
	onSuccess(data) {
		const warehouses = data?.message || data || [];
		warehousesList.value = warehouses;
	},
	onError(error) {
		log.error("Error loading warehouses:", error);
		warehousesList.value = [];
	},
});

// Watch for profile changes to load warehouses
watch(
	() => shiftStore.profileName,
	(newProfile) => {
		if (newProfile) {
			warehousesResource.reload();
		}
	},
	{ immediate: true }
);

// Computed for warehouses - returns all warehouses for the company
const profileWarehouses = computed(() => {
	if (warehousesList.value.length > 0) {
		return warehousesList.value.map((w) => ({
			name: w.name,
			warehouse: w.warehouse_name || w.name,
		}));
	}
	// Fallback to profile warehouse if API hasn't loaded yet
	if (shiftStore.profileWarehouse) {
		return [
			{
				name: shiftStore.profileWarehouse,
				warehouse: shiftStore.profileWarehouse,
			},
		];
	}
	return [];
});

const canAccessShiftActions = computed(() => shiftStore.hasOpenShift);
const showShiftSwitcher = ref(false);

async function handleUserMenuOpened() {
	if (shiftStore.hasOpenShift && posSettingsStore.enableMultiShift) {
		await shiftStore.fetchAvailableShifts();
	}
}

async function handleSwitchShift(openingShiftName) {
	if (!openingShiftName || openingShiftName === shiftStore.currentShift?.name) {
		return;
	}

	if (cartStore.invoiceItems.length > 0) {
		const confirmed = window.confirm(
			__("You have items in the current cart. Switching shifts will clear the cart. Continue?")
		);
		if (!confirmed) return;
		cartStore.clearCart();
	}

	uiStore.isLoading = true;
	try {
		await shiftStore.switchToShift(openingShiftName);
		await bootstrapStore.loadInitialData(openingShiftName, true);
		itemStore.invalidateCache();
		await Promise.allSettled([
			itemStore.loadAllItems(shiftStore.profileName, true),
			handleShiftOpened(),
		]);
		showSuccess(__("Switched to {0}", [shiftStore.profileName]));
	} catch (error) {
		log.error("Failed to switch shift:", error);
		uiStore.showError(__("Error"), error?.message || __("Failed to switch shift"));
	} finally {
		uiStore.isLoading = false;
	}
}

/** Desk link only for users with the Nexus POS Manager role (from bootstrap API). */
const canSwitchToDesk = computed(() => Boolean(bootstrapStore.data?.can_switch_to_desk));

// Resize state
let resizeState = null;
let bodyStyleSnapshot = null;

onMounted(async () => {
	// Window resize listeners (passive for better performance)
	const handleResize = () => {
		uiStore.setWindowWidth(window.innerWidth);
		updateLayoutBounds();
	};
	window.addEventListener("resize", handleResize, { passive: true });

	// Set up real-time stock update listener
	const cleanup = onStockUpdate(async (stockUpdates) => {
		// Filter updates to only include items from our warehouse(s)
		const profileWarehouses = shiftStore.profileWarehouse
			? [shiftStore.profileWarehouse]
			: warehousesList.value.map((w) => w.warehouse_name || w.name);

		const relevantUpdates = stockUpdates.filter((update) =>
			profileWarehouses.includes(update.warehouse)
		);

		if (relevantUpdates.length > 0) {
			// Apply stock updates - Pinia auto-updates UI!
			stockStore.update(relevantUpdates);
			await offlineWorker.updateStockQuantities(relevantUpdates);
		}
	});

	// Set up POS events listeners
	// Listen to warehouse changes from settings
	onWarehouseChanged(async ({ newWarehouse, oldWarehouse }) => {
		log.info(`Event: Warehouse changed from ${oldWarehouse} to ${newWarehouse}`);
		await handleWarehouseChanged(newWarehouse);
	});

	// Listen to pricing changes from settings
	onPricingChanged(async ({ changes }) => {
		log.info("Event: Pricing settings changed", changes);

		// Update tax_inclusive setting if it changed
		if (changes.hasOwnProperty("tax_inclusive")) {
			const newTaxInclusive = changes.tax_inclusive.new;
			log.info(
				`Updating tax_inclusive from ${changes.tax_inclusive.old} to ${newTaxInclusive}`
			);

			// Update the cart store tax inclusive setting
			cartStore.setTaxInclusive(newTaxInclusive);

			// Reload tax rules to ensure they're applied with the new setting
			// This is critical because tax_inclusive affects how taxes are calculated
			try {
				log.info("Reloading tax rules with new tax_inclusive setting...");
				await cartStore.loadTaxRules(shiftStore.currentShift?.pos_profile, {
					tax_inclusive: newTaxInclusive,
				});
				log.info("Tax rules reloaded successfully");
			} catch (error) {
				log.error("Failed to reload tax rules:", error);
			}
		}

		// Recalculate cart items if there are any
		if (cartStore.invoiceItems.length > 0) {
			cartStore.invoiceItems.forEach((item) => {
				cartStore.recalculateItem(item);
			});
			cartStore.rebuildIncrementalCache();

			const message = changes.hasOwnProperty("tax_inclusive")
				? __("Tax mode updated. Cart recalculated with new tax settings.")
				: __("Discount settings changed. Cart recalculated.");

			showSuccess(message);
		} else if (changes.hasOwnProperty("tax_inclusive")) {
			// Show feedback even if cart is empty
			showSuccess(
				changes.tax_inclusive.new
					? __(
							"Prices are now tax-inclusive. This will apply to new items added to cart."
					  )
					: __(
							"Prices are now tax-exclusive. This will apply to new items added to cart."
					  )
			);
		}
	});

	// Listen to stock policy changes
	onStockPolicyChanged(({ changes, requiresReload }) => {
		log.info("Event: Stock policy changed", changes);

		if (changes.allow_negative_stock) {
			const isNowAllowed = changes.allow_negative_stock.new;

			const message = isNowAllowed
				? __("Negative stock sales are now allowed")
				: __("Negative stock sales are now restricted");

			showSuccess(message);
		}
	});

	// Listen to sales operations changes
	onSalesOperationsChanged(({ changes }) => {
		log.info("Event: Sales operations settings changed", changes);

		// Reload settings in the store to get fresh values
		posSettingsStore.reloadSettings();

		// Show notification for specific important changes
		const changeLabels = {
			allow_credit_sale: __("Credit Sale"),
			allow_return: __("Returns"),
			allow_write_off_change: __("Write Off Change"),
			allow_partial_payment: __("Partial Payment"),
			silent_print: __("Silent Print"),
		};

		const changedSettings = Object.keys(changes)
			.map((key) => changeLabels[key])
			.filter(Boolean)
			.join(", ");

		if (changedSettings) {
			showSuccess(__("{0} settings applied immediately", [changedSettings]));
		}
	});

	// Listen to general settings changes (catch-all for any setting change)
	onSettingsChanged(async ({ changes }) => {
		log.info("Event: Settings changed", changes);

		// Reload settings to ensure all computed properties are fresh
		await posSettingsStore.reloadSettings();

		// Reconfigure session lock in case security settings changed
		configureSessionLock({
			enabled: posSettingsStore.enableSessionLock,
			timeoutMinutes: posSettingsStore.sessionLockTimeout,
		});
	});

	// QZ Tray lifecycle — lazy connect when silent print is enabled
	watch(
		() => posSettingsStore.silentPrint,
		async (enabled) => {
			if (enabled) {
				await qzConnect();
			} else {
				await qzDisconnect();
			}
		},
		{ immediate: true }
	);

	// Keep cart taxInclusive reactive whenever POS Settings updates (reloadSettings / bootstrap)
	watch(
		() => posSettingsStore.settings.tax_inclusive,
		(val) => {
			if (val !== undefined) {
				cartStore.setTaxInclusive(Boolean(val));
			}
		}
	);

	// Store cleanup function for unmount
	onUnmounted(() => {
		cleanup();
		stopActivityTracking();
		qzDisconnect();
		window.removeEventListener("pagehide", flushActiveCartRecoveryBeforeUnload);
		window.removeEventListener("offlineCustomerSynced", handleOfflineCustomerSynced);
		if (cartRecoveryVerificationTimer) {
			window.clearTimeout(cartRecoveryVerificationTimer);
			cartRecoveryVerificationTimer = null;
		}
	});

	window.addEventListener("offlineCustomerSynced", handleOfflineCustomerSynced);

	try {
		// Start timers for current time and shift duration
		shiftStore.startTimers();

		// Skip heavy initialization if already completed for this profile+shift
		// (e.g., remount from translationVersion change). Pinia stores are
		// singletons — their state survives component remounts.
		// We include the shift name in the key so that a different user's shift
		// (even on the same POS Profile) correctly triggers re-initialization.
		const currentInitKey = `${shiftStore.profileName}::${shiftStore.currentShift?.name}`;
		if (_initializedKey && _initializedKey === currentInitKey) {
			log.debug("Skipping init — already initialized (remount)");
			startActivityTracking();
			updateLayoutBounds();
			return;
		}

		// If another mount is already running init, wait for it instead of duplicating
		if (_posInitPromise) {
			log.debug("Init already in progress, waiting...");
			try {
				await _posInitPromise;
			} catch {
				// Original caller handles errors; this mount just waits
			}
			if (_initializedKey) startActivityTracking();
			updateLayoutBounds();
			return;
		}

		_posInitPromise = initPOS();
		await _posInitPromise;
		_posInitPromise = null;

		// Start session lock tracking only after POS is fully ready
		if (_initializedKey) startActivityTracking();

		updateLayoutBounds();
	} catch (error) {
		_posInitPromise = null;
		log.error("Error checking shift:", error);
	} finally {
		uiStore.setLoading(false);
	}

	async function initPOS() {
		const hasShift = await shiftStore.checkShift();

		if (!hasShift) {
			uiStore.showOpenShiftDialog = true;
			return;
		}

		if (!shiftStore.currentProfile) return;

		cartStore.posProfile = shiftStore.profileName;
		cartStore.posOpeningShift = shiftStore.currentShift?.name;

		// Set warehouse context early (synchronous, no API call)
		if (shiftStore.profileWarehouse) {
			stockStore.setWarehouse(shiftStore.profileWarehouse);
		}

		// Fire independent operations in parallel while settings load.
		// CRITICAL: Load tax rules IMMEDIATELY after settingsPromise resolves —
		// never block tax rules behind preloadDataForOffline (which can take 5-30s).
		const settingsPromise = posSettingsStore.loadSettings(shiftStore.profileName);

		const fastOps = Promise.allSettled([
			cartStore.setDefaultCustomer(),
			draftsStore.updateDraftsCount(),
		]);

		// Start offline preload in the background without blocking tax rules or cart init
		Promise.resolve(
			offlineStore.isOffline
				? offlineStore.checkOfflineCacheAvailability(shiftStore.profileName)
				: offlineStore.preloadDataForOffline(shiftStore.currentProfile)
		).catch((err) => log.warn("Background offline preload warning:", err));

		// Wait only for settings + fast startup ops
		const [settingsResult] = await Promise.allSettled([settingsPromise, fastOps]);

		if (settingsResult.status === "rejected") {
			log.error("Failed to load POS settings:", settingsResult.reason);
			return;
		}

		log.info("POS Settings loaded:", {
			allowPartialPayment: posSettingsStore.allowPartialPayment,
			taxInclusive: posSettingsStore.settings?.tax_inclusive,
		});

		// Configure session lock from settings
		configureSessionLock({
			enabled: posSettingsStore.enableSessionLock,
			timeoutMinutes: posSettingsStore.sessionLockTimeout,
		});

		// Load tax rules immediately (depends only on settings being loaded)
		await cartStore.loadTaxRules(shiftStore.profileName, posSettingsStore.settings);

		// Restore the active POS transaction only after default customer/settings/tax rules are ready
		await restoreActiveCartRecovery(shiftStore.profileName);
		verifyActiveCartRecoveryAfterInit(shiftStore.profileName);

		_initializedKey = `${shiftStore.profileName}::${shiftStore.currentShift?.name}`;
	}
});

watch(
	() => shiftStore.hasOpenShift,
	(value) => {
		if (value && typeof window !== "undefined") {
			updateLayoutBounds();
			return;
		}

		uiStore.showDraftDialog = false;
		uiStore.showHistoryDialog = false;
		uiStore.showReturnDialog = false;
	}
);

// Watch for cart changes to re-apply offers
// Comprehensive watcher that detects all cart changes including:
// - Items added/removed (length changes)
// - Quantity changes
// - Rate/price changes
// - Discount changes
// - Item properties that affect offers
watch(
	() => computeCartHash(),
	(newHash) => {
		// Only proceed if there are applied offers
		if (cartStore.appliedOffers.length === 0) {
			return;
		}

		// Skip if cart content hasn't actually changed
		if (newHash === previousCartHash) {
			return;
		}

		previousCartHash = newHash;

		// Clear existing timer to prevent multiple API calls
		if (offerReapplyTimer.value) {
			clearTimeout(offerReapplyTimer.value);
		}

		// Set new timer - reapply offers after 500ms of no changes
		offerReapplyTimer.value = setTimeout(async () => {
			await cartStore.reapplyOffer(shiftStore.currentProfile);
		}, 500);
	}
);

// Watch for customer changes - customer affects which offers are applicable
watch(
	() => cartStore.customer,
	(newCustomer, oldCustomer) => {
		const newCustomerName = newCustomer?.name || newCustomer;
		const oldCustomerName = oldCustomer?.name || oldCustomer;

		// Only reapply if customer actually changed
		if (newCustomerName !== oldCustomerName) {
			// Auto-route Credit customers (credit_limit > 0) to Delivery / Sales Order mode
			if (posSettingsStore.allowSalesOrder && !posSettingsStore.createOnlySalesOrder) {
				const creditLimit = Number(newCustomer?.credit_limit || 0);
				if (creditLimit > 0) {
					cartStore.setTargetDoctype("Sales Order");
				} else if (!posSettingsStore.enableGasMode) {
					cartStore.setTargetDoctype("Sales Invoice");
				}
			}

			// Clear existing timer
			if (offerReapplyTimer.value) {
				clearTimeout(offerReapplyTimer.value);
			}

			// Reapply offers immediately when customer changes
			// This will discover newly eligible offers even if cart has no current offers
			offerReapplyTimer.value = setTimeout(async () => {
				await cartStore.reapplyOffer(shiftStore.currentProfile);
			}, 300);
		}
	},
	{ deep: true }
);

// Watch for applied offers changes - handle when offers are added/removed
watch(
	() => cartStore.appliedOffers.length,
	() => {
		// When offers are added or removed, update the cart hash to reflect new state
		if (cartStore.invoiceItems.length > 0) {
			previousCartHash = computeCartHash();
		}
	}
);

// ============================================================================
// PERIODIC STOCK SYNC - Setup when items are loaded
// ============================================================================

// Track if periodic sync has been initialized
let periodicSyncConfigured = false;
let lastSyncWarehouse = null;
let lastSyncItemSignature = "";

// Watch for items to be loaded or changed, then configure periodic stock sync
watch(
	() => {
		const items = itemStore.allItems;
		const warehouse = shiftStore.profileWarehouse;
		const count = items.length;

		// Create signature from item codes to detect catalog changes even with same count
		const signature =
			count > 0
				? `${items[0]?.item_code || ""}-${items[Math.floor(count / 2)]?.item_code || ""}-${
						items[count - 1]?.item_code || ""
				  }`
				: "";

		return { count, warehouse, signature };
	},
	async ({ count, warehouse, signature }, oldValue) => {
		// Only proceed if we have a warehouse and items are loaded
		if (!warehouse || count === 0) return;

		const warehouseChanged = warehouse !== lastSyncWarehouse;
		const itemsChanged = signature !== lastSyncItemSignature;

		// Initial configuration when items first load
		if (!periodicSyncConfigured && count > 0) {
			log.info(`Items loaded (${count}), configuring periodic stock sync`);
			await setupPeriodicStockSync(warehouse);
			periodicSyncConfigured = true;
			lastSyncWarehouse = warehouse;
			lastSyncItemSignature = signature;
		}
		// Update configuration when warehouse changes or items change (including replacements)
		else if (periodicSyncConfigured && (warehouseChanged || itemsChanged)) {
			if (warehouseChanged) {
				log.info(
					`Warehouse changed (${lastSyncWarehouse} → ${warehouse}), updating periodic stock sync`
				);
			} else {
				log.info(
					`Items changed (catalog replacement or new items), updating periodic stock sync`
				);
			}
			await updatePeriodicStockSyncItems(warehouse);
			lastSyncWarehouse = warehouse;
			lastSyncItemSignature = signature;
		}
	}
);

onUnmounted(() => {
	window.removeEventListener("resize", () => {
		uiStore.setWindowWidth(window.innerWidth);
		updateLayoutBounds();
	});
	stopResize();

	// Stop periodic stock sync on unmount
	offlineWorker.stopStockSync().catch(() => {});
});

// ============================================================================
// PERIODIC STOCK SYNC
// ============================================================================

/**
 * Setup and start periodic stock sync from worker (called when items first load)
 */
async function setupPeriodicStockSync(warehouse) {
	try {
		// Stock sync configuration lives in POS Settings (قرار الجرد);
		// localStorage is only a fallback for offline startup.
		let syncEnabled = false;
		let syncIntervalMs = 60000; // Default 60 seconds

		if (posSettingsStore.isLoaded) {
			syncEnabled = Boolean(Number(posSettingsStore.settings.enable_auto_stock_sync || 0));
			syncIntervalMs = (Number(posSettingsStore.settings.stock_sync_interval) || 60) * 1000;
		} else {
			try {
				const savedSettings = localStorage.getItem("pos_stock_sync_settings");
				if (savedSettings) {
					const parsed = JSON.parse(savedSettings);
					syncEnabled = parsed.enabled ?? false;
					syncIntervalMs = (parsed.intervalSeconds ?? 60) * 1000;
				}
			} catch (error) {
				log.error("Failed to load stock sync settings:", error);
			}
		}

		// Get all currently loaded item codes from the item store
		const itemCodes = itemStore.allItems.map((item) => item.item_code);

		// Configure stock sync with warehouse and items
		const config = await offlineWorker.configureStockSync({
			warehouse,
			itemCodes,
			intervalMs: syncIntervalMs,
		});

		log.info("Periodic stock sync configured:", config);

		// Only start sync if user has enabled it
		if (syncEnabled) {
			const result = await offlineWorker.startStockSync();
			log.success("Periodic stock sync started:", result.status);
			isStockSyncActive.value = true;
		} else {
			log.info("Stock sync is disabled in settings (not starting)");
			isStockSyncActive.value = false;
		}

		// Listen for stock sync completion events (regardless of enabled state)
		window.addEventListener("stockSyncComplete", handleStockSyncComplete);
		window.addEventListener("stockSyncError", handleStockSyncError);

		// Poll stock sync status every 10 seconds to update the indicator
		const statusPollInterval = setInterval(async () => {
			try {
				const status = await offlineWorker.getStockSyncStatus();
				isStockSyncActive.value = status.enabled;
			} catch (error) {
				// Ignore errors
			}
		}, 10000);

		// Cleanup on unmount
		onUnmounted(() => {
			clearInterval(statusPollInterval);
		});
	} catch (error) {
		log.error("Failed to setup periodic stock sync:", error);
	}
}

/**
 * Handle stock sync completion from worker
 */
async function handleStockSyncComplete(event) {
	const { updated, total, duration } = event.detail;

	log.success(`Background stock sync: ${updated}/${total} items updated in ${duration}ms`);

	// The worker has already updated IndexedDB
	// Now we need to refresh the Pinia stock store from IndexedDB or server
	if (updated > 0) {
		// Trigger a refresh of displayed stock
		// Note: refresh() now preserves reservations internally
		try {
			await stockStore.refresh(null, shiftStore.profileWarehouse);
		} catch (err) {
			log.error("Failed to refresh stock after background sync:", err);
		}

		// Refresh cache stats to update the "Last Sync" timestamp in the tooltip
		try {
			const stats = await offlineWorker.getCacheStats(shiftStore.profileName);
			itemStore.cacheStats = stats;
		} catch (error) {
			log.error("Failed to refresh cache stats:", error);
		}
	}
}

/**
 * Handle stock sync errors from worker
 */
function handleStockSyncError(event) {
	const { message } = event.detail;
	log.warn("Background stock sync error:", message);
}

/**
 * Update periodic stock sync with newly loaded items
 * Called when more items are loaded dynamically (pagination, background cache)
 */
async function updatePeriodicStockSyncItems(warehouse) {
	try {
		// Get all currently loaded item codes
		const itemCodes = itemStore.allItems.map((item) => item.item_code);

		// Reconfigure worker with updated item list
		await offlineWorker.configureStockSync({
			warehouse,
			itemCodes,
			// Keep existing interval setting
		});

		log.info(`Updated periodic stock sync with ${itemCodes.length} items`);
	} catch (error) {
		log.error("Failed to update periodic stock sync items:", error);
	}
}

// Cleanup event listeners on unmount
onUnmounted(() => {
	window.removeEventListener("stockSyncComplete", handleStockSyncComplete);
	window.removeEventListener("stockSyncError", handleStockSyncError);
});

// Handlers
async function handleShiftOpened() {
	uiStore.showOpenShiftDialog = false;
	if (!shiftStore.currentProfile) return;

	cartStore.posProfile = shiftStore.profileName;
	cartStore.posOpeningShift = shiftStore.currentShift?.name;

	// Set warehouse context early (synchronous, no API call)
	if (shiftStore.profileWarehouse) {
		stockStore.setWarehouse(shiftStore.profileWarehouse);
	}

	// Mirror initPOS: do NOT block loadTaxRules behind preloadDataForOffline
	const settingsPromise = posSettingsStore.loadSettings(shiftStore.profileName);

	const fastOps = Promise.allSettled([
		cartStore.setDefaultCustomer(),
		draftsStore.updateDraftsCount(),
	]);

	Promise.resolve(
		offlineStore.isOffline
			? offlineStore.checkOfflineCacheAvailability(shiftStore.profileName)
			: offlineStore.preloadDataForOffline(shiftStore.currentProfile)
	).catch((err) => log.warn("Background offline preload warning:", err));

	const [settingsResult] = await Promise.allSettled([settingsPromise, fastOps]);

	if (settingsResult.status === "rejected") {
		log.error("Failed to load POS settings:", settingsResult.reason);
		return;
	}

	// Configure session lock from settings
	configureSessionLock({
		enabled: posSettingsStore.enableSessionLock,
		timeoutMinutes: posSettingsStore.sessionLockTimeout,
	});

	// Load tax rules immediately (depends only on settings being loaded)
	await cartStore.loadTaxRules(shiftStore.profileName, posSettingsStore.settings);

	// Restore an interrupted transaction after the new shift has completed initialization.
	await restoreActiveCartRecovery(shiftStore.profileName);
	verifyActiveCartRecoveryAfterInit(shiftStore.profileName);

	_initializedKey = `${shiftStore.profileName}::${shiftStore.currentShift?.name}`;

	// Start session lock tracking now that a shift is open and POS is ready
	startActivityTracking();
	showSuccess(__("You can now start making sales"));
}

async function handleShiftClosed() {
	uiStore.showCloseShiftDialog = false;
	showSuccess(__("Shift closed successfully"));

	// Check if logout should happen after closing shift
	if (logoutAfterClose.value) {
		logoutAfterClose.value = false;
		_initializedKey = null;
		await cleanupUserSession();
		session.logout.submit();
	} else {
		setTimeout(() => {
			uiStore.showOpenShiftDialog = true;
		}, 500);
	}
}

function handleItemSelected(item, autoAdd = false) {
	// Auto-add mode
	if (autoAdd) {
		try {
			// Check if item has resolved barcode data (weighted/priced)
			if (item.resolved_qty && item.resolved_barcode_type) {
				// Get the unit price for the resolved UOM from uom_prices, or fall back to item rate
				const resolvedUom = item.resolved_uom || item.uom;
				const unitRate = item.uom_prices?.[resolvedUom] || item.rate;

				const resolvedItem = {
					...item,
					uom: resolvedUom,
					rate: unitRate,
					price_list_rate: unitRate,
					is_resolved_barcode: true, // Mark as readonly
				};
				cartStore.addItem(resolvedItem, item.resolved_qty, true, shiftStore.currentProfile);
			} else {
				cartStore.addItem(item, 1, true, shiftStore.currentProfile);
			}
		} catch (error) {
			uiStore.showError(
				__("Insufficient Stock"),
				error.message,
				__("Item: {0}", [item.item_code])
			);
		}
		return;
	}

	// Early out-of-stock guard — prevent opening dialogs for zero-stock items
	// Full qty validation happens in cartStore.addItem()
	if (!item.has_variants && settingsStore.shouldEnforceStockValidation() && shouldValidateItemStock(item)) {
		const actualQty = item.actual_qty ?? item.stock_qty ?? 0;
		if (actualQty <= 0) {
			uiStore.showError(
				__("Insufficient Stock"),
				__('"{0}" is out of stock in warehouse "{1}".', [
					item.item_name,
					item.warehouse || shiftStore.profileWarehouse,
				]),
				__("Item: {0}", [item.item_code])
			);
			return;
		}
	}

	// Check for variants
	if (item.has_variants) {
		cartStore.setPendingItem(item, 1, "variant");
		uiStore.showItemSelectionDialog = true;
		return;
	}

	// Check for UOMs
	if (item.item_uoms && item.item_uoms.length > 0) {
		cartStore.setPendingItem(item, 1, "uom");
		uiStore.showItemSelectionDialog = true;
		return;
	}

	// Check for batch/serial
	if (item.has_batch_no || item.has_serial_no) {
		cartStore.setPendingItem(item, 1);
		uiStore.showBatchSerialDialog = true;
		return;
	}

	// Check for restaurant modifiers
	if (
		posSettingsStore.restaurantAllowModifiers &&
		itemsWithModifiers.value.has(item.item_code)
	) {
		modifierDialogItem.value = item;
		showModifierDialog.value = true;
		return;
	}

	// Add to cart
	try {
		cartStore.addItem(item, 1, false, shiftStore.currentProfile);
	} catch (error) {
		uiStore.showError(
			__("Insufficient Stock"),
			error.message,
			__("Item: {0}", [item.item_code])
		);
	}
}

async function handleEditItem(updatedItem) {
	await cartStore.updateItemDetails(updatedItem.item_code, updatedItem);
}

function handleAdditionalDiscountUpdate(discountAmount) {
	// Update the additional discount value in the cart store
	cartStore.additionalDiscount = discountAmount;

	// Rebuild the cache to recalculate totals
	cartStore.rebuildIncrementalCache();
}

async function handleCustomerSelected(selectedCustomer) {
	if (selectedCustomer) {
		await cartStore.setCustomer(selectedCustomer);
		await customerDisplayStore.refreshCustomerFinancials(selectedCustomer);
		customerDisplayStore.syncCartNow();
		uiStore.showCustomerDialog = false;
		showSuccess(__("{0} selected", [selectedCustomer.customer_name]));

		if (pendingPaymentAfterCustomer.value) {
			pendingPaymentAfterCustomer.value = false;
			uiStore.showPaymentDialog = true;
		}
	} else {
		await cartStore.setCustomer(null);
		await customerDisplayStore.refreshCustomerFinancials(null);
		customerDisplayStore.syncCartNow();
	}
}

function handleCreateCustomer(searchValue) {
	editCustomer.value = null; // Clear edit mode
	uiStore.setInitialCustomerName(searchValue || "");
	uiStore.showCreateCustomerDialog = true;
}

function handleEditCustomer(customer) {
	editCustomer.value = customer; // Set customer for edit mode
	uiStore.setInitialCustomerName("");
	uiStore.showCreateCustomerDialog = true;
}

function handleProceedToPayment() {
	if (cartStore.isEmpty) {
		showWarning(__("Please add items to cart before proceeding to payment"));
		return;
	}

	const customerValue = cartStore.customer?.name || cartStore.customer;
	if (!customerValue && !shiftStore.profileCustomer) {
		showWarning(__("Please select a customer before proceeding"));
		uiStore.showCustomerDialog = true;
		pendingPaymentAfterCustomer.value = true;
		return;
	}

	// If targetDoctype is Sales Order and direct credit is enabled, submit directly on account without payment dialog
	if (cartStore.targetDoctype === "Sales Order" && posSettingsStore.directCreditSalesOrder) {
		handlePaymentCompleted({
			payments: [],
			change_amount: 0,
			is_partial_payment: false,
			is_credit_sale: true,
			paid_amount: 0,
			outstanding_amount: cartStore.grandTotal,
			delivery_date: new Date().toISOString().split("T")[0],
		});
		return;
	}

	uiStore.showPaymentDialog = true;
}

async function handleDeleteFailedInvoice() {
	if (!uiStore.errorRetryActionData?.failedInvoiceId) return;

	const invoiceId = uiStore.errorRetryActionData.failedInvoiceId;
	uiStore.clearError();

	try {
		await offlineStore.deleteOfflineInvoice(invoiceId);
	} catch (error) {
		// Error is handled in the store
	}
}

async function handleErrorRetry() {
	uiStore.clearError();
	if (uiStore.errorRetryAction === "payment") {
		setTimeout(() => {
			uiStore.showPaymentDialog = true;
		}, 300);
	} else if (uiStore.errorRetryAction === "sync") {
		await offlineStore.loadPendingInvoices();
		setTimeout(() => {
			handleSyncClick();
		}, 300);
	}
}

async function handlePaymentCompleted(paymentData) {
	try {
		// Payment Hub and online checkout require a real ERPNext Customer ID.
		const pendingCustomerId = cartStore.customer?.name || cartStore.customer;

		if (String(pendingCustomerId || "").startsWith("pos_customer_")
			&& !offlineStore.isOffline && navigator.onLine) {
			await syncPendingOfflineCustomers();

			const resolvedId = await resolveOfflineCustomerId(pendingCustomerId);

			if (!resolvedId) {
				showError(__("Customer synchronization is pending. Please retry."));
				return;
			}

			await cartStore.setCustomer({
				...(typeof cartStore.customer === "object" ? cartStore.customer : {}),
				name: resolvedId,
				offline_pending: false,
			});
		}

		const customerValue = cartStore.customer?.name || cartStore.customer;
		if (!customerValue && !shiftStore.profileCustomer) {
			showWarning(__("Please select a customer before proceeding"));
			uiStore.showPaymentDialog = false;
			uiStore.showCustomerDialog = true;
			return;
		}

		customerDisplayStore.setPayment(paymentData);

		cartStore.payments = [];
		if (paymentData.payments && Array.isArray(paymentData.payments)) {
			paymentData.payments.forEach((p) => {
				cartStore.payments.push({
					...p,
					mode_of_payment: p.mode_of_payment,
					amount: p.amount,
					type: p.type,
				});
			});
		}

		// Store sales team data if provided
		if (paymentData.sales_team && Array.isArray(paymentData.sales_team)) {
			cartStore.salesTeam = paymentData.sales_team;
		} else {
			cartStore.salesTeam = [];
		}

		// Set delivery date for Sales Orders
		if (paymentData.delivery_date) {
			cartStore.setDeliveryDate(paymentData.delivery_date);
		}

		// Set write-off amount if provided
		if (paymentData.write_off_amount && paymentData.write_off_amount > 0) {
			cartStore.setWriteOffAmount(paymentData.write_off_amount);
		}

		// Delete draft if it exists (since we're submitting/saving invoice)
		const draftIdToDelete = cartStore.currentDraftId;

		if (offlineStore.isOffline) {
			// Use the same item transformation as online flow for consistency
			// This ensures rate, discount_percentage, discount_amount, and pricing_rules
			// are all correctly formatted for ERPNext
			const preparedItems = cartStore.formatItemsForSubmission(cartStore.invoiceItems);

			const invoiceData = {
				pos_profile: cartStore.posProfile,
				posa_pos_opening_shift: cartStore.posOpeningShift,
				customer: customerValue || shiftStore.profileCustomer,
				items: preparedItems,
				payments: JSON.parse(JSON.stringify(cartStore.payments)),
				sales_team: JSON.parse(JSON.stringify(cartStore.salesTeam || [])),
				grand_total: cartStore.grandTotal,
				total_tax: cartStore.totalTax,
				total_discount: cartStore.totalDiscount,
				write_off_amount: paymentData.write_off_amount || 0,
			};

			const offlineSaveResult = await offlineStore.saveInvoiceOffline(invoiceData);
			uiStore.showSuccess(
				offlineSaveResult?.offline_id || "OFFLINE-PENDING",
				cartStore.grandTotal,
				paymentData.paid_amount
			);
			customerDisplayStore.showCompleted({ invoice: invoiceData, payment: paymentData });
			uiStore.showPaymentDialog = false;
			discardActiveCartRecovery();
			cartStore.clearCart();
			// Reset cart hash after successful payment
			previousCartHash = "";

			// Delete draft after successful save
			if (draftIdToDelete) {
				draftsStore.deleteDraft(draftIdToDelete);
			}

			showSuccess(__("Invoice saved offline. Will sync when online"));

			if (shiftStore.autoPrintEnabled || posSettingsStore.printReceiptOnOrderComplete || posSettingsStore.silentPrint) {
				await handlePrintInvoice({
					...invoiceData,
					offline_id: offlineSaveResult?.offline_id || "OFFLINE-PENDING",
					company: shiftStore.profileCompany,
					currency: shiftStore.profileCurrency,
					customer_name: cartStore.customer?.customer_name || customerValue || shiftStore.profileCustomer,
				});
			}
		} else {
			// Get item codes from cart before clearing
			const soldItemCodes = cartStore.invoiceItems.map((item) => item.item_code);

			// Capture lines for the kitchen tickets BEFORE the cart is cleared.
			const kitchenLines = cartStore.invoiceItems.map((item) => ({
				item_code: item.item_code,
				item_name: item.item_name,
				qty: item.quantity,
				modifier_summary: item.modifier_summary || "",
				item_note: item.item_note || "",
			}));

			const extraPayload = {};
			if (paymentData?.otp_code) extraPayload.otp_code = paymentData.otp_code;
			if (paymentData?.send_whatsapp) {
				extraPayload.send_whatsapp = 1;
				if (paymentData?.whatsapp_mobile) extraPayload.whatsapp_mobile = paymentData.whatsapp_mobile;
			}
			const result = await cartStore.submitInvoice(extraPayload);

			if (result?.otp_required) {
				pendingOtpPaymentData.value = paymentData;
				deliveryOtpCode.value = "";
				deliveryOtpError.value = "";
				deliveryOtpAttempts.value = 0;
				deliveryOtpMaskedMobile.value = result.masked_mobile || "";
				showDeliveryOtpDialog.value = true;
				return;
			}

			if (result) {
				showDeliveryOtpDialog.value = false;
				pendingOtpPaymentData.value = null;
				deliveryOtpCode.value = "";
				deliveryOtpError.value = "";
				deliveryOtpAttempts.value = 0;
				const invoiceName = result.name || result.message?.name || __("Unknown");
				const invoiceTotal = result.grand_total || result.total || 0;
				const paidAmount = paymentData.paid_amount || invoiceTotal;
				const deliveryNoteName = result.delivery_note || result.message?.delivery_note;

				if (deliveryNoteName) {
					showSuccess(
						__("Sales Order {0} and Delivery Note {1} completed successfully", [
							invoiceName,
							deliveryNoteName,
						])
					);
				}

				const currentCustomerName = cartStore.customer?.customer_name || cartStore.customer?.name || null;
				const currentOrderNumber = result.mu_order_number || null;
				const currentOrderType = posSettingsStore.restaurantAllowOrderType
					? (result.mu_order_type || cartStore.orderType)
					: null;

				customerDisplayStore.showCompleted({ invoice: result, payment: paymentData });
				uiStore.showPaymentDialog = false;
				discardActiveCartRecovery();
				cartStore.clearCart();
				// Reset cart hash after successful payment
				previousCartHash = "";

				// Delete draft after successful submission
				if (draftIdToDelete) {
					draftsStore.deleteDraft(draftIdToDelete);
				}

				// Refresh stock in background without blocking the cashier
				stockStore
					.refresh(soldItemCodes, shiftStore.profileWarehouse)
					.catch((err) => log.debug("Background stock refresh warning:", err));

				// Fire kitchen tickets (grouped by station → printer). No-op if disabled or no
				// kitchen printers are configured. Non-blocking; never fails the sale.
				if (posSettingsStore.restaurantAllowKitchenPrinters) {
					printKitchenTickets(
						shiftStore.profileName,
						kitchenLines,
						invoiceName,
						null,
						currentCustomerName,
						currentOrderNumber,
						currentOrderType
					).catch(
						(err) => log.debug("Kitchen print failed:", err)
					);
				}


				const submittedDoctype =
					result.doctype ||
					result.message?.doctype ||
					(deliveryNoteName || String(invoiceName).startsWith("SAL-ORD-") ? "Sales Order" : "Sales Invoice");

				if (submittedDoctype === "Sales Order") {
					// Delivery orders are sent via WhatsApp PDF; return straight to the sale screen without printing.
					if (!deliveryNoteName) {
						showSuccess(__("Delivery Order {0} created and sent via WhatsApp", [invoiceName]));
					}
				} else if (paymentData?.send_whatsapp && posSettingsStore.whatsappDigitalReceiptEnabled) {
					// Digital WhatsApp receipt chosen: skip paper print and return straight to the sale screen.
					showSuccess(__("Invoice {0} created and sent via WhatsApp", [invoiceName]));
				} else if (shiftStore.autoPrintEnabled || posSettingsStore.printReceiptOnOrderComplete || posSettingsStore.silentPrint) {
					showSuccess(__("Invoice {0} created and sent to printer", [invoiceName]));
					handlePrintInvoice({
						name: invoiceName,
						doctype: submittedDoctype,
						pos_profile: shiftStore.profileName,
						print_html: result.print_html,
						print_style: result.print_style,
					}).catch((error) => {
						log.error("Auto-print error:", error);
						showWarning(__("Invoice {0} created but print failed", [invoiceName]));
					});
				} else {
					uiStore.showSuccess(invoiceName, invoiceTotal, paidAmount, submittedDoctype);
					showSuccess(__("Invoice {0} created successfully", [invoiceName]));
				}
			}
		}
	} catch (error) {
		log.error("Error submitting invoice:", error);
		const errorContext = parseError(error);
		const errMsg = errorContext.message || __("An unexpected error occurred");

		if (showDeliveryOtpDialog.value) {
			deliveryOtpError.value = errMsg;
			deliveryOtpCode.value = "";
			deliveryOtpAttempts.value = isOtpExhaustedMessage(errMsg)
				? 3
				: deliveryOtpAttempts.value + 1;
			return;
		}

		uiStore.showPaymentDialog = false;

		uiStore.showError(
			errorContext.title || __("Error"),
			errMsg,
			errorContext.technicalDetails || null,
			errorContext.retryable ? "payment" : null
		);

		if (errorContext.type === "error") {
			showError(errorContext.message);
		} else if (errorContext.type === "warning") {
			showWarning(errorContext.message);
		} else {
			showWarning(errorContext.message);
		}
	}
}

function handleClearCart() {
	if (cartStore.isEmpty) return;
	uiStore.showClearCartDialog = true;
}

function confirmClearCart() {
	discardActiveCartRecovery();
	try {
		const profile = String(shiftStore.profileName || "default");
		sessionStorage.removeItem(`posnext_payment_sales_person_recovery_v1:${profile}`);
	} catch (error) {
		log.warn("Could not discard Sales Person recovery:", error);
	}
	customerDisplayStore.clearToIdle();
	cartStore.clearCart();
	// Reset cart hash when cart is cleared
	previousCartHash = "";
	uiStore.showClearCartDialog = false;
	showSuccess(__("All items removed from cart"));
}

async function handleOptionSelected(option) {
	if (!cartStore.pendingItem) return;

	try {
		if (option.type === "variant") {
			const variant = option.data;

			// Early out-of-stock guard for variants
			// Full qty validation happens in cartStore.addItem()
			if (settingsStore.shouldEnforceStockValidation() && shouldValidateItemStock(variant)) {
				const actualQty = variant.actual_qty ?? 0;
				if (actualQty <= 0) {
					uiStore.showError(
						__("Insufficient Stock"),
						__('"{0}" is out of stock in warehouse "{1}".', [
							variant.item_name,
							variant.warehouse || shiftStore.profileWarehouse,
						]),
						__("Item: {0}", [variant.item_code])
					);
					return;
				}
			}

			if (variant.item_uoms && variant.item_uoms.length > 0) {
				cartStore.setPendingItem(variant, cartStore.pendingItemQty, "uom");
				return;
			}

			if (variant.has_batch_no || variant.has_serial_no) {
				cartStore.setPendingItem(variant, cartStore.pendingItemQty);
				uiStore.showItemSelectionDialog = false;
				uiStore.showBatchSerialDialog = true;
			} else {
				try {
					cartStore.addItem(
						variant,
						cartStore.pendingItemQty,
						false,
						shiftStore.currentProfile
					);
					uiStore.showItemSelectionDialog = false;
					cartStore.clearPendingItem();
					showSuccess(__("{0} added to cart", [variant.item_name]));
				} catch (error) {
					showError(error.message);
				}
			}
		} else if (option.type === "uom") {
			const qty = option.quantity || cartStore.pendingItemQty;
			const pricing = await cartStore.resolveUomPricing(
				cartStore.pendingItem, option.uom, option.conversion_factor, qty
			);

			const itemToAdd = {
				...cartStore.pendingItem,
				uom: option.uom,
				conversion_factor: option.conversion_factor,
				rate: pricing.rate,
				price_list_rate: pricing.price_list_rate,
			};

			if (itemToAdd.has_batch_no || itemToAdd.has_serial_no) {
				cartStore.setPendingItem(itemToAdd, qty);
				uiStore.showItemSelectionDialog = false;
				uiStore.showBatchSerialDialog = true;
			} else {
				try {
					cartStore.addItem(itemToAdd, qty, false, shiftStore.currentProfile);
					uiStore.showItemSelectionDialog = false;
					cartStore.clearPendingItem();
					showSuccess(__("{0} ({1}) added to cart", [itemToAdd.item_name, option.uom]));
				} catch (error) {
					showError(error.message);
				}
			}
		}
	} catch (error) {
		log.error("Error handling option selection:", error);
		showError(__("Failed to process selection. Please try again."));
	}
}

function handleCloseShift() {
	if (!canAccessShiftActions.value) {
		return;
	}

	uiStore.showCloseShiftDialog = true;
}

function openDraftDialog() {
	if (!canAccessShiftActions.value) {
		return;
	}

	uiStore.showDraftDialog = true;
}

function openHistoryDialog() {
	if (!canAccessShiftActions.value) {
		return;
	}

	uiStore.showHistoryDialog = true;
}

function openReturnDialog() {
	if (!canAccessShiftActions.value) {
		return;
	}

	uiStore.showReturnDialog = true;
}

function switchToDesk() {
	if (!canAccessShiftActions.value || !canSwitchToDesk.value || typeof window === "undefined") {
		return;
	}

	window.location.assign("/app");
}

function formatCurrency(amount) {
	return Number.parseFloat(amount || 0).toFixed(2);
}

async function confirmLogout() {
	logoutAfterClose.value = false;
	_initializedKey = null;
	await cleanupUserSession();
	session.logout.submit();
}

function logoutWithCloseShift() {
	// Open close shift dialog and remember to logout after closing
	logoutAfterClose.value = true;
	uiStore.showLogoutDialog = false;
	uiStore.showCloseShiftDialog = true;
}

async function handleSaveDraft() {
	const savedDraft = await draftsStore.saveDraftInvoice(
		cartStore.invoiceItems,
		cartStore.customer,
		cartStore.posProfile,
		cartStore.appliedOffers,
		cartStore.currentDraftId
	);
	if (savedDraft) {
		discardActiveCartRecovery();
		cartStore.clearCart();
		// Reset cart hash when cart is saved as draft and cleared
		previousCartHash = "";
	}
}

async function handleLoadDraft(draft) {
	try {
		// If current cart has items, save it as draft before loading new one
		if (!cartStore.isEmpty) {
			const saved = await draftsStore.saveDraftInvoice(
				cartStore.invoiceItems,
				cartStore.customer,
				cartStore.posProfile,
				cartStore.appliedOffers,
				cartStore.currentDraftId
			);

			if (!saved) {
				showError(
					__(
						"Failed to save current cart. Draft loading cancelled to prevent data loss."
					)
				);
				return;
			}
			// No need to clear here as we're about to overwrite cart contents
		}

		const draftData = await draftsStore.loadDraft(draft);
		cartStore.invoiceItems = draftData.items;
		cartStore.setCustomer(draftData.customer);
		cartStore.currentDraftId = draft.draft_id; // Set current draft ID

		// Rebuild incremental cache to recalculate totals
		cartStore.rebuildIncrementalCache();

		// Restore applied offers if they were saved
		if (draftData.applied_offers && draftData.applied_offers.length > 0) {
			cartStore.appliedOffers = draftData.applied_offers;
			// Trigger offer reapplication to ensure they apply to all items
			await cartStore.reapplyOffer(shiftStore.currentProfile);
		}

		// Initialize cart hash for the loaded cart so watchers work correctly
		previousCartHash = computeCartHash();

		uiStore.showDraftDialog = false;
	} catch (error) {
		log.error("Error loading draft:", error);
	}
}

function handleReturnCreated(returnInvoice) {
	// Success message is already shown by ReturnInvoiceDialog
	log.debug("Return invoice created:", returnInvoice.name);
	customerDisplayStore.showCompleted({ invoice: returnInvoice, mode: "RETURN" });
}

function handleDiscountApplied(discount) {
	cartStore.applyDiscountToCart(discount);
	uiStore.showCouponDialog = false;
}

function handleDiscountRemoved() {
	cartStore.removeDiscountFromCart();
}

async function handleApplyOffer(offer) {
	const success = await cartStore.applyOffer(
		offer,
		shiftStore.currentProfile,
		offersDialogRef.value
	);
	if (success) {
		uiStore.showOffersDialog = false;
	}
}

function handleBatchSerialSelected(batchSerial) {
	if (cartStore.pendingItem) {
		// Use quantity from batchSerial if provided (for multiple serial numbers), otherwise use pendingItemQty
		const qty = batchSerial.quantity || cartStore.pendingItemQty;
		const itemToAdd = {
			...cartStore.pendingItem,
			quantity: qty,
			...batchSerial,
		};
		try {
			cartStore.addItem(itemToAdd, qty, false, shiftStore.currentProfile);
			cartStore.clearPendingItem();
		} catch (error) {
			showError(error.message);
		}
	}
}

function handleOfflineCustomerSynced(event) {
	const { offlineId, serverId } = event.detail || {};
	if (!offlineId || !serverId) return;

	customerSearchStore.replaceOfflineCustomer(offlineId, serverId);

	const selected = cartStore.customer;
	const selectedId = selected?.name || selected;

	if (selectedId === offlineId) {
		const resolved = typeof selected === "object"
			? { ...selected, name: serverId, offline_pending: false }
			: { name: serverId, customer_name: serverId };

		cartStore.setCustomer(resolved);
	}
}

async function handleCustomerCreated(newCustomer) {
	cartStore.setCustomer(newCustomer);
	uiStore.showCreateCustomerDialog = false;
	editCustomer.value = null; // Clear edit mode

	// Add new customer to IndexedDB cache for instant search availability
	await customerSearchStore.addCustomerToCache(newCustomer);

	showSuccess(__("{0} created and selected", [newCustomer.customer_name]));
}

async function handleCustomerUpdated(updatedCustomer) {
	cartStore.setCustomer(updatedCustomer);
	uiStore.showCreateCustomerDialog = false;
	editCustomer.value = null; // Clear edit mode

	// Update customer in IndexedDB cache for instant search availability
	await customerSearchStore.addCustomerToCache(updatedCustomer);

	showSuccess(__("{0} updated", [updatedCustomer.customer_name]));
}

async function handleRefresh() {
	try {
		log.info("Manual refresh initiated (items, customers, stock)");

		// Refresh items, customers, and stock in parallel
		await Promise.all([
			// Refresh items from server (force server fetch)
			itemStore.loadAllItems(shiftStore.profileName, true),
			// Refresh customers from server (force reload)
			customerSearchStore.loadAllCustomers(shiftStore.profileName, true),
			// Refresh stock from server (preserves reservations internally)
			stockStore.refresh(null, shiftStore.profileWarehouse),
		]);

		// Refresh cache stats to update "Last Updated" timestamp
		const stats = await offlineWorker.getCacheStats(shiftStore.profileName);
		itemStore.cacheStats = stats;

		log.success("Manual refresh completed (items, customers, stock)");
	} catch (error) {
		log.error("Manual refresh failed:", error);
	}
}

function goHome() {
	// Navigate to Frappe app route '/app'
	if (window.frappe?.set_route) {
		window.frappe.set_route('/app');
	} else {
		// Fallback: use window.location if frappe is not available
		window.location.href = '/app';
	}
}
function handleClearCache() {
	showClearCacheDialog.value = true;
}

async function confirmClearCache() {
	try {
		// Keep overlay open to show clearing animation
		log.info("Clearing cached data...");

		// Import the clear functions from db.js
		const { clearCachedData, clearBrowserCache } = await import("@/utils/offline/db.js");

		// Clear IndexedDB cache (preserves invoices, drafts, and settings by default)
		const dbResult = await clearCachedData({
			preserveInvoices: true,
			preserveDrafts: true,
			preserveSettings: true,
		});

		// Clear browser localStorage and sessionStorage
		const browserResult = clearBrowserCache();

		if (dbResult.success && browserResult.success) {
			log.success("Cache cleared successfully", {
				db: dbResult.cleared,
				browser: browserResult.cleared,
			});

			// Invalidate item store cache
			itemStore.invalidateCache();

			// Reload items to fetch fresh data
			if (itemsSelectorRef.value) {
				await itemsSelectorRef.value.loadItems();
			}

			// Refresh stock
			await stockStore.refresh(null, shiftStore.profileWarehouse);

			// Update cache stats
			const stats = await offlineWorker.getCacheStats(shiftStore.profileName);
			itemStore.cacheStats = stats;

			// Close overlay and reset state
			showClearCacheDialog.value = false;
			if (clearCacheOverlayRef.value) {
				clearCacheOverlayRef.value.reset();
			}

			showSuccess(__("All cached data has been cleared successfully"));
		} else {
			throw new Error("Failed to clear cache completely");
		}
	} catch (error) {
		log.error("Error clearing cache:", error);

		// Close overlay on error
		showClearCacheDialog.value = false;
		if (clearCacheOverlayRef.value) {
			clearCacheOverlayRef.value.reset();
		}

		showError(__("Failed to clear cache. Please try again."));
	}
}

async function handleEditOfflineInvoice(invoice) {
	try {
		discardActiveCartRecovery();
		cartStore.clearCart();

		const invoiceData = invoice.data;

		if (invoiceData.customer) {
			cartStore.setCustomer(invoiceData.customer);
		}

		if (invoiceData.items && invoiceData.items.length > 0) {
			for (const item of invoiceData.items) {
				// Use autoAdd=true to skip stock validation when loading saved invoices
				// Check both quantity and qty fields since items are stored with 'quantity'
				cartStore.addItem(
					item,
					item.quantity || item.qty || 1,
					true,
					shiftStore.currentProfile
				);
			}
		}

		// Initialize cart hash for the loaded cart so watchers work correctly
		previousCartHash = computeCartHash();

		await offlineStore.deleteOfflineInvoice(invoice.id);

		showSuccess(__("Invoice loaded to cart for editing"));
	} catch (error) {
		log.error("Error editing offline invoice:", error);
	}
}

async function handleDeleteOfflineInvoice(invoiceId) {
	try {
		await offlineStore.deleteOfflineInvoice(invoiceId);
	} catch (error) {
		log.error("Error deleting offline invoice:", error);
	}
}

async function handleSyncClick() {
	if (offlineStore.hasPendingInvoices) {
		await offlineStore.loadPendingInvoices();
		uiStore.showOfflineInvoicesDialog = true;
		return;
	}

	showSuccess(__("No pending invoices to sync"));
}

async function handleSyncAll() {
	if (offlineStore.isOffline) {
		showWarning(__("Cannot sync while offline"));
		return;
	}

	try {
		const result = await offlineStore.syncAllPending();

		// Refresh stock after successful sync (when online)
		if (result.success > 0 && itemsSelectorRef.value) {
			await itemsSelectorRef.value.loadItems();
		}

		if (result.failed > 0 && result.errors && result.errors.length > 0) {
			const firstError = result.errors[0];
			const errorContext = parseError(firstError.error);

			uiStore.showError(
				errorContext.title,
				__(
					"Failed to sync invoice for {0}\n\n{1}\n\nYou can delete this invoice from the offline queue if you don't need it.",
					[firstError.customer, errorContext.message]
				),
				errorContext.technicalDetails || __("Invoice ID: {0}", [firstError.invoiceId]),
				"sync",
				{ failedInvoiceId: firstError.invoiceId }
			);
		} else if (result.failed > 0) {
			showWarning(__("{0} invoice(s) failed to sync", [result.failed]));
		}
	} catch (error) {
		log.error("Sync error:", error);
		const errorContext = parseError(error);
		uiStore.showError(
			errorContext.title,
			errorContext.message,
			errorContext.technicalDetails,
			"sync"
		);
	}
}

// Resizable layout helpers
function updateLayoutBounds() {
	if (!containerRef.value) return;
	const containerWidth = containerRef.value.offsetWidth;
	uiStore.updateLayoutBounds(containerWidth);
}

function startResize(event) {
	if (!containerRef.value || !dividerRef.value) {
		return;
	}
	if (event.isPrimary === false) {
		return;
	}
	if (event.button !== undefined && event.button !== 0 && event.pointerType !== "touch") {
		return;
	}

	updateLayoutBounds();

	resizeState = {
		pointerId: event.pointerId,
		startX: event.clientX,
		startWidth: uiStore.leftPanelWidth,
		containerWidth: containerRef.value?.offsetWidth ?? 1120,
	};

	uiStore.setResizing(true);

	bodyStyleSnapshot = {
		cursor: document.body.style.cursor,
		userSelect: document.body.style.userSelect,
	};

	// Add document-level event listeners for dragging
	document.addEventListener("pointermove", handleResize);
	document.addEventListener("pointerup", stopResize);
	document.addEventListener("pointercancel", stopResize);

	dividerRef.value.setPointerCapture?.(event.pointerId);
	document.body.style.cursor = "col-resize";
	document.body.style.userSelect = "none";
	event.preventDefault();
}

function handleResize(event) {
	if (
		!uiStore.isResizing ||
		!resizeState ||
		(event.pointerId ?? resizeState.pointerId) !== resizeState.pointerId
	) {
		return;
	}

	event.preventDefault();

	const containerWidth = containerRef.value?.offsetWidth ?? resizeState.containerWidth;
	resizeState.containerWidth = containerWidth;

	const deltaX = event.clientX - resizeState.startX;
	// In RTL, dragging right should decrease width, so invert deltaX
	const adjustedDelta = isRTL.value ? -deltaX : deltaX;
	const rawWidth = resizeState.startWidth + adjustedDelta;

	uiStore.setLeftPanelWidth(rawWidth, containerWidth, true);
}

function stopResize(event) {
	if (!uiStore.isResizing || !resizeState) {
		return;
	}

	if (event?.pointerId !== undefined && event.pointerId !== resizeState.pointerId) {
		return;
	}

	if (event?.preventDefault) {
		event.preventDefault();
	}

	// Remove document-level event listeners
	document.removeEventListener("pointermove", handleResize);
	document.removeEventListener("pointerup", stopResize);
	document.removeEventListener("pointercancel", stopResize);

	if (dividerRef.value?.hasPointerCapture?.(resizeState.pointerId)) {
		dividerRef.value.releasePointerCapture(resizeState.pointerId);
	}

	uiStore.setResizing(false);
	resizeState = null;
	restoreBodyStyles();
	updateLayoutBounds();
}

function restoreBodyStyles() {
	if (!bodyStyleSnapshot) {
		return;
	}

	document.body.style.cursor = bodyStyleSnapshot.cursor || "";
	document.body.style.userSelect = bodyStyleSnapshot.userSelect || "";
	bodyStyleSnapshot = null;
}

// Management and Promotion handlers
function handleManagementMenuClick(menuItem) {
	if (menuItem === "promotions") {
		showPromotionManagement.value = true;
	} else if (menuItem === "settings") {
		// شاشة الإعدادات الأصلية مباشرة (أُزيلت شاشة التفضيلات الموازية بقرار الجرد)
		showPOSSettings.value = true;
	} else if (menuItem === "invoices") {
		// Invoice Management loads paginated data on demand. Avoid preloading
		// hundreds of invoices before opening the screen.
		draftsStore.loadDrafts();
		showInvoiceManagement.value = true;
	} else if (menuItem === "products") {
		// Open Stock Lookup dialog in search mode
		showStockLookup.value = true;
	} else if (menuItem === "voucher") {
		showVoucherRedeem.value = true;
	} else if (menuItem === "cash") {
		handleOpenCashDisbursement();
	} else if (menuItem === "customer-orders") {
		showCustomerOrders.value = true;
	}
}

// Handle invoice actions from InvoiceManagement
function handleViewInvoice(invoice) {
	selectedInvoiceForView.value = invoice.name || invoice;
	showInvoiceDetail.value = true;
}

// Handle opening cash disbursement.
// Policy and account are owned by the POS Profile (mu_allow_cash_expense +
// mu_cash_expense_account); profilePrintOptions.allowCashExpense already
// reflects both, so the button only shows when the branch is configured.
function handleOpenCashDisbursement() {
	if (!profilePrintOptions.value.allowCashExpense) {
		showWarning(
			__("Please enable cash expense and set an expense account in the POS Profile first.")
		);
		return;
	}
	showCashDisbursement.value = true;
}

// Handle cash disbursement event
function onCashDisbursed(data) {
	log.info("Cash disbursed:", data);
	// Could emit to shift summary or trigger any UI update here if needed
}

// Centralized print handler - uses printInvoice.js utilities
async function handlePrintInvoice(invoiceData, paper = "thermal") {
	try {
		const isOfflineInvoice =
			!navigator.onLine ||
			offlineStore.isOffline ||
			!invoiceData?.name ||
			String(invoiceData.name).startsWith("offline_") ||
			Boolean(invoiceData?.offline_id);

		if (isOfflineInvoice && Array.isArray(invoiceData?.items)) {
			const useQZ =
				paper === "thermal" &&
				(posSettingsStore.silentPrint || shiftStore.currentProfile?.mu_default_print_method === "QZ Tray");
			await printOfflineReceipt(invoiceData, { useQZ });
			return;
		}

		// Silent print path — send directly to thermal printer via QZ Tray
		if (paper === "thermal" && posSettingsStore.silentPrint) {
			const cachedFormat =
				profilePrintOptions.value?.print_format ||
				shiftStore.currentProfile?.mu_thermal_print_format ||
				shiftStore.currentProfile?.print_format ||
				null;
			const result = await printWithSilentFallback(
				{ ...invoiceData, pos_profile: invoiceData?.pos_profile || shiftStore.profileName },
				cachedFormat
			);
			if (!result.success) throw new Error("Both QZ Tray and browser printing failed");
			if (result.method === "browser") log.info("Used browser print fallback");
			return;
		}

		// Standard browser print path (use client-side receipt when offline or offline-id)
		if (invoiceData.name && navigator.onLine && !String(invoiceData.name).startsWith("offline_")) {
			const isDeliveryOrder = invoiceData?.doctype === "Sales Order" || String(invoiceData.name).startsWith("SAL-ORD-");
			const cachedFormat = isDeliveryOrder
				? (profilePrintOptions.value?.delivery_print_format || shiftStore.currentProfile?.mu_delivery_print_format || null)
				: paper === "a4"
					? (profilePrintOptions.value?.a4_print_format || shiftStore.currentProfile?.mu_a4_print_format || null)
					: (profilePrintOptions.value?.print_format || shiftStore.currentProfile?.mu_thermal_print_format || shiftStore.currentProfile?.print_format || null);
			const cachedLetterhead = profilePrintOptions.value?.letter_head || shiftStore.currentProfile?.letter_head || null;
			await printInvoiceByName(
				invoiceData.name,
				cachedFormat,
				cachedLetterhead,
				paper,
				invoiceData?.pos_profile || shiftStore.profileName,
				invoiceData?.doctype || null
			);
		} else if (invoiceData.items && Array.isArray(invoiceData.items)) {
			await printInvoice({ ...invoiceData, pos_profile: shiftStore.profileName });
		}
	} catch (error) {
		log.error("Error printing invoice:", error);
		window.frappe?.msgprint({
			title: "Error",
			message: "Failed to print invoice",
			indicator: "red",
		});
	}
}

// Send an invoice summary to the customer over WhatsApp (best-effort).
async function handleWhatsappInvoice(invoiceData) {
	const name = invoiceData?.name;
	if (!name) return;
	try {
		await call("pos_next.api.whatsapp_invoice.send_invoice_whatsapp", {
			invoice: name,
			pos_profile: shiftStore.profileName,
		});
		showSuccess(__("Invoice sent via WhatsApp"));
	} catch (e) {
		showError(e?.messages?.[0] || e?.message || __("Failed to send invoice via WhatsApp"));
	}
}

// Note: handleLoadDraft already exists above, will delegate to it
function handleLoadDraftFromManagement(draft) {
	handleLoadDraft(draft);
	showInvoiceManagement.value = false;
}

function handleDeleteDraft(draftId) {
	draftsStore.deleteDraft(draftId);
}

async function handleWarehouseChanged(newWarehouse) {
	log.info("Warehouse changed to:", newWarehouse);

	try {
		// Update the shift store with new warehouse
		if (shiftStore.currentProfile) {
			shiftStore.currentProfile.warehouse = newWarehouse;
		}

		// Clear item search cache to force reload from new warehouse
		itemStore.invalidateCache();

		// Reload items with new warehouse stock quantities
		if (itemsSelectorRef.value) {
			await itemsSelectorRef.value.loadItems();
		}

		showSuccess(__("Switched to {0}. Stock quantities refreshed.", [newWarehouse]));
	} catch (error) {
		log.error("Error handling warehouse change:", error);
		showWarning(__("Warehouse updated but failed to reload stock. Please refresh manually."));
	}
}

function handlePromotionSaved(data) {
	showSuccess(data.message || __("Promotion saved successfully"));
}

// Optimized tab switching for mobile with RAF for smooth transitions
function handleTabSwitch(tab) {
	// Use requestAnimationFrame to ensure smooth transitions
	requestAnimationFrame(() => {
		uiStore.setMobileTab(tab);
	});
}

onUnmounted(() => {
	customerDisplayStore.stop();
});
</script>
