package com.rktech.kalnirnay2027

import android.app.Activity
import android.view.ViewGroup
import android.webkit.JavascriptInterface
import android.widget.FrameLayout
import com.google.android.gms.ads.*
import com.google.android.gms.ads.appopen.AppOpenAd
import com.google.android.gms.ads.interstitial.InterstitialAd
import com.google.android.gms.ads.interstitial.InterstitialAdLoadCallback

object AdMobManager {
    // Google Test IDs for v1 testing (v2 madhe real IDs taku)
    private const val APP_OPEN_ID = "ca-app-pub-3940256099942544/9257395921"
    private const val BANNER_ID = "ca-app-pub-3940256099942544/6300978111"
    private const val INTERSTITIAL_ID = "ca-app-pub-3940256099942544/1033173712"

    private var appOpenShown = false
    private var interstitialAd: InterstitialAd? = null
    private var clickCount = 0

    class Bridge(private val activity: Activity) {
        @JavascriptInterface
        fun onSectionChange() {
            clickCount++
            if (clickCount >= 3) {
                clickCount = 0
                activity.runOnUiThread { showInterstitial(activity) }
            }
        }
    }

    fun init(activity: Activity, bannerContainer: FrameLayout) {
        MobileAds.initialize(activity) {
            activity.runOnUiThread {
                loadAndShowAppOpen(activity)
                loadBanner(activity, bannerContainer)
                loadInterstitial(activity)
            }
        }
    }

    private fun loadAndShowAppOpen(activity: Activity) {
        if (appOpenShown) return
        AppOpenAd.load(
            activity,
            APP_OPEN_ID,
            AdRequest.Builder().build(),
            object : AppOpenAd.AppOpenAdLoadCallback() {
                override fun onAdLoaded(ad: AppOpenAd) {
                    if (!appOpenShown && !activity.isFinishing) {
                        appOpenShown = true
                        ad.show(activity)
                    }
                }
                override fun onAdFailedToLoad(err: LoadAdError) {}
            }
        )
    }

    private fun loadBanner(activity: Activity, container: FrameLayout) {
        val adView = AdView(activity).apply {
            setAdSize(AdSize.BANNER)
            adUnitId = BANNER_ID
            layoutParams = FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        }
        container.removeAllViews()
        container.addView(adView)
        adView.loadAd(AdRequest.Builder().build())
    }

    private fun loadInterstitial(activity: Activity) {
        InterstitialAd.load(
            activity,
            INTERSTITIAL_ID,
            AdRequest.Builder().build(),
            object : InterstitialAdLoadCallback() {
                override fun onAdLoaded(ad: InterstitialAd) { interstitialAd = ad }
                override fun onAdFailedToLoad(err: LoadAdError) { interstitialAd = null }
            }
        )
    }

    private fun showInterstitial(activity: Activity) {
        if (interstitialAd != null) {
            interstitialAd?.show(activity)
            interstitialAd = null
            loadInterstitial(activity)
        } else {
            loadInterstitial(activity)
        }
    }
}
