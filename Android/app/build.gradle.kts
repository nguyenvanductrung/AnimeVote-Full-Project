plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "com.example.animevote"
    compileSdk = 35
    defaultConfig { applicationId = "com.example.animevote"; minSdk = 26; targetSdk = 35; versionCode = 1; versionName = "1.0" }
    buildFeatures { buildConfig = true; viewBinding = true }
    buildTypes {
        debug {
            if (providers.gradleProperty("verificationInstall").isPresent) {
                applicationIdSuffix = ".verification"
            }
            val apiUrl = providers.gradleProperty("apiUrl").orElse("http://10.0.2.2:5058/")
            buildConfigField("String", "API_BASE_URL", "\"${apiUrl.get()}\"")
        }
        release { buildConfigField("String", "API_BASE_URL", "\"${providers.gradleProperty("releaseApiUrl").orElse("https://example.invalid/").get()}\"") }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation("androidx.activity:activity-ktx:1.8.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-savedstate:2.6.2")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.6.2")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.6.2")
    implementation("androidx.recyclerview:recyclerview:1.3.2")
    implementation("com.squareup.retrofit2:retrofit:2.11.0")
    implementation("com.squareup.retrofit2:converter-gson:2.11.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
}
