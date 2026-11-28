plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.cellicomsoft.rpgmakertoandroid"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.example.rpgmakergame"
        resValue("string", "app_name", "RPG Maker Game")
        versionCode = 1
        versionName = "1.0.0"
        
        minSdk = 24
        targetSdk = 34
    }

    sourceSets {
        getByName("main") {
            assets.srcDirs("../game_assets/src/main/assets")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
        debug {
            // Debug build
        }
    }
    
    // Do not compress game files to ensure instant streaming and clean loading
    androidResources {
        noCompress.add("json")
        noCompress.add("ogg")
        noCompress.add("m4a")
        noCompress.add("png")
        noCompress.add("jpg")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
    kotlinOptions {
        jvmTarget = "1.8"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("androidx.appcompat:appcompat:1.6.1")
    implementation("androidx.webkit:webkit:1.10.0")
}
