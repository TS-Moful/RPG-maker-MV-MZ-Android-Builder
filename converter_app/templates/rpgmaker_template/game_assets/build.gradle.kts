plugins {
    id("com.android.asset-pack")
}

assetPack {
    packName.set("game_assets") // Directory name for the asset pack
    dynamicDelivery { // Play Asset Delivery configuration
        deliveryType.set("install-time") // Pack will be downloaded alongside the app
    }
}
