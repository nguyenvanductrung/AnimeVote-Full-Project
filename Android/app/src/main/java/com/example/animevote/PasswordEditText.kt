package com.example.animevote

import android.content.Context
import android.graphics.Rect
import android.text.method.PasswordTransformationMethod
import android.util.AttributeSet
import android.view.MotionEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.EditText

/** Password field with a touch and accessibility action for visibility. */
class PasswordEditText @JvmOverloads constructor(
    context: Context, attrs: AttributeSet? = null
) : EditText(context, attrs) {
    private var revealed = false
    init {
        setCompoundDrawablesWithIntrinsicBounds(0, 0, R.drawable.ic_visibility, 0)
        compoundDrawablePadding = (8 * resources.displayMetrics.density).toInt()
    }
    private fun toggleVisibility() {
        revealed = !revealed
        val cursor = selectionEnd.coerceAtLeast(0)
        transformationMethod = if (revealed) null else PasswordTransformationMethod.getInstance()
        setSelection(cursor.coerceAtMost(text.length))
        announceForAccessibility(context.getString(if (revealed) R.string.hide_password else R.string.show_password))
    }
    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (event.x >= width - paddingEnd - (36 * resources.displayMetrics.density)) {
            if (event.action == MotionEvent.ACTION_UP) toggleVisibility()
            return true
        }
        return super.onTouchEvent(event)
    }
    override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo) {
        super.onInitializeAccessibilityNodeInfo(info)
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(
            android.R.id.toggle, context.getString(if (revealed) R.string.hide_password else R.string.show_password)))
    }
    override fun performAccessibilityAction(action: Int, arguments: android.os.Bundle?): Boolean {
        if (action == android.R.id.toggle) { toggleVisibility(); return true }
        return super.performAccessibilityAction(action, arguments)
    }
}
