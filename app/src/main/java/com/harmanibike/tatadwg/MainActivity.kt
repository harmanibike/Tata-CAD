package com.harmanibike.tatadwg

import android.app.Activity
import android.os.Bundle
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.net.Uri
import android.view.MotionEvent
import android.view.ScaleGestureDetector
import android.view.View
import android.view.ViewConfiguration
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import java.io.BufferedReader
import java.io.InputStreamReader
import kotlin.math.*

data class CadLine(val x1: Double,val y1: Double,val x2: Double,val y2: Double,val layer: String = "0")
data class CadCircle(val x: Double,val y: Double,val r: Double,val layer: String = "0")
data class CadArea(val layer: String, val area: Double)
data class CadText(val x: Double, val y: Double, val value: String, val height: Double, val layer: String = "0")
data class CadDoc(val lines: List<CadLine>,val circles: List<CadCircle>,val bounds: DoubleArray,val layers: Set<String> = setOf("0"), val areas: List<CadArea> = emptyList(), val texts: List<CadText> = emptyList())

class MainActivity : Activity() {
    private lateinit var canvasView: CadCanvas
    private lateinit var status: TextView
    private val pick = 41
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(18,22,29)) }
        val bar=LinearLayout(this).apply { orientation=LinearLayout.HORIZONTAL; setPadding(8,8,8,8) }
        fun btn(label:String, action:()->Unit)=Button(this).apply { text=label; setOnClickListener { action() } }
        bar.addView(btn("Buka DXF") { openFile() })
        bar.addView(btn("Zoom +") { canvasView.zoom(1.25f) })
        bar.addView(btn("Zoom −") { canvasView.zoom(0.8f) })
        bar.addView(btn("Reset") { canvasView.resetView() })
        bar.addView(btn("Layer") { showLayers() })
        bar.addView(btn("Luas") { showAreas() })
        bar.addView(btn("Ukur") { canvasView.toggleMeasure(); status.text = if(canvasView.measureMode) "Ukur jarak: ketuk titik pertama" else "Mode ukur dimatikan" })
        root.addView(bar)
        canvasView=CadCanvas(this)
        root.addView(canvasView,LinearLayout.LayoutParams(-1,0,1f))
        status=TextView(this).apply { setTextColor(Color.WHITE); text="Tata DWG CAD • Buka file DXF untuk mulai"; setPadding(12,10,12,10) }
        root.addView(status)
        canvasView.onMeasureResult = { result -> status.text = result }
        setContentView(root)
    }
    private fun showLayers() {
        val names = canvasView.documentLayers().toList().sorted()
        if(names.isEmpty()) return
        val checked = names.map { canvasView.isLayerVisible(it) }.toBooleanArray()
        android.app.AlertDialog.Builder(this).setTitle("Tampilkan layer")
            .setMultiChoiceItems(names.toTypedArray(), checked) { _, which, value -> canvasView.setLayerVisible(names[which], value) }
            .setPositiveButton("Selesai", null).show()
    }
    private fun showAreas() {
        val areas = canvasView.documentAreas()
        if (areas.isEmpty()) {
            Toast.makeText(this, "Belum ada LWPOLYLINE tertutup untuk dihitung", Toast.LENGTH_LONG).show()
            return
        }
        val items = areas.mapIndexed { index, item ->
            "Bentuk ${index + 1} • Layer ${item.layer} • Luas: %.3f unit²".format(item.area)
        }.toTypedArray()
        android.app.AlertDialog.Builder(this).setTitle("Luas bidang tertutup").setItems(items, null)
            .setPositiveButton("Tutup", null).show()
    }
    private fun openFile() {
        val i=Intent(Intent.ACTION_OPEN_DOCUMENT).apply { addCategory(Intent.CATEGORY_OPENABLE); type="*/*"; putExtra(Intent.EXTRA_MIME_TYPES,arrayOf("application/dxf","application/octet-stream","text/plain")) }
        startActivityForResult(i,pick)
    }
    @Deprecated("Legacy activity result for broad Android compatibility")
    override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?) {
        super.onActivityResult(requestCode,resultCode,data)
        if(requestCode==pick && resultCode==RESULT_OK) {
            val uri=data?.data ?: return
            try {
                contentResolver.openInputStream(uri)?.use { input ->
                    val text=BufferedReader(InputStreamReader(input)).readText()
                    val doc=DxfReader.parse(text)
                    canvasView.setDocument(doc)
                    status.text="DXF • ${doc.lines.size} garis • ${doc.circles.size} lingkaran • ${doc.texts.size} teks • ${doc.layers.size} layer"
                }
            } catch(e:Exception) { Toast.makeText(this,"Gagal membuka DXF: ${e.message}",Toast.LENGTH_LONG).show() }
        }
    }
}

class CadCanvas(context: android.content.Context): View(context) {
    private var doc=CadDoc(emptyList(),emptyList(),doubleArrayOf(0.0,0.0,100.0,100.0))
    private var scale=1f
    private var panX=0f
    private var panY=0f
    private var lastX=0f
    private var lastY=0f
    private var downX=0f
    private var downY=0f
    private var touchMoved=false
    private val touchSlop=ViewConfiguration.get(context).scaledTouchSlop
    private val visibleLayers = mutableSetOf<String>()
    var measureMode = false
        private set
    private var measureFirst: Pair<Double,Double>? = null
    var onMeasureResult: ((String) -> Unit)? = null
    fun documentLayers() = doc.layers
    fun documentAreas() = doc.areas
    fun isLayerVisible(name:String) = name in visibleLayers
    fun setLayerVisible(name:String, visible:Boolean) { if(visible) visibleLayers.add(name) else visibleLayers.remove(name); invalidate() }
    fun toggleMeasure() { measureMode = !measureMode; measureFirst = null; invalidate() }
    private val scaleDetector = ScaleGestureDetector(context, object : ScaleGestureDetector.SimpleOnScaleGestureListener() {
        override fun onScale(detector: ScaleGestureDetector): Boolean {
            scale = (scale * detector.scaleFactor).coerceIn(0.05f, 80f)
            invalidate()
            return true
        }
    })
    private val linePaint=Paint(3).apply { color=Color.rgb(80,210,255); style=Paint.Style.STROKE; strokeWidth=2f }
    private val gridPaint=Paint(3).apply { color=Color.rgb(42,51,64); strokeWidth=1f }
    private val textPaint=Paint(3).apply { color=Color.LTGRAY; textSize=24f }
    fun setDocument(d:CadDoc) { doc=d; visibleLayers.clear(); visibleLayers.addAll(d.layers); measureFirst=null; resetView(); invalidate() }
    fun zoom(f:Float) { scale=(scale*f).coerceIn(0.05f,80f); invalidate() }
    fun resetView() { scale=1f; panX=0f; panY=0f; invalidate() }
    override fun onDraw(c:Canvas) {
        super.onDraw(c); c.drawColor(Color.rgb(13,17,23))
        val step=48f
        var x=panX%step; while(x<width){c.drawLine(x,0f,x,height.toFloat(),gridPaint);x+=step}
        var y=panY%step; while(y<height){c.drawLine(0f,y,width.toFloat(),y,gridPaint);y+=step}
        val b=doc.bounds; val w=(b[2]-b[0]).coerceAtLeast(1.0); val h=(b[3]-b[1]).coerceAtLeast(1.0)
        val fit=min((width-48f)/w.toFloat(),(height-48f)/h.toFloat()).coerceAtLeast(.001f)
        val s=fit*scale
        fun px(v:Double)=width/2f+(v-(b[0]+b[2])/2).toFloat()*s+panX
        fun py(v:Double)=height/2f-(v-(b[1]+b[3])/2).toFloat()*s+panY
        doc.lines.filter { it.layer in visibleLayers }.forEach { c.drawLine(px(it.x1),py(it.y1),px(it.x2),py(it.y2),linePaint) }
        doc.circles.filter { it.layer in visibleLayers }.forEach { c.drawCircle(px(it.x),py(it.y),(it.r*s).toFloat().coerceAtLeast(1f),linePaint) }
        doc.texts.filter { it.layer in visibleLayers }.forEach {
            textPaint.textSize = (it.height * s).toFloat().coerceIn(8f, 96f)
            c.drawText(it.value, px(it.x), py(it.y), textPaint)
        }
        if(doc.lines.isEmpty() && doc.circles.isEmpty() && doc.texts.isEmpty()) c.drawText("Buka file DXF",32f,56f,textPaint)
        if(measureMode) c.drawText(if(measureFirst==null) "UKUR: pilih titik pertama" else "UKUR: pilih titik kedua",24f,34f,textPaint)
    }
    override fun onTouchEvent(e:MotionEvent):Boolean {
        scaleDetector.onTouchEvent(e)
        when(e.actionMasked) {
            MotionEvent.ACTION_DOWN -> { lastX=e.x; lastY=e.y; downX=e.x; downY=e.y; touchMoved=false }
            MotionEvent.ACTION_POINTER_DOWN -> { touchMoved=true; lastX=e.x; lastY=e.y }
            MotionEvent.ACTION_MOVE -> {
                if (hypot((e.x-downX).toDouble(), (e.y-downY).toDouble()) > touchSlop) touchMoved=true
                if (e.pointerCount == 1 && !scaleDetector.isInProgress) {
                    panX += e.x - lastX
                    panY += e.y - lastY
                    invalidate()
                }
                lastX=e.x
                lastY=e.y
            }
        }
        if(e.actionMasked == MotionEvent.ACTION_UP && measureMode && e.pointerCount == 1 && !touchMoved && !scaleDetector.isInProgress) {
            val b=doc.bounds; val w=(b[2]-b[0]).coerceAtLeast(1.0); val h=(b[3]-b[1]).coerceAtLeast(1.0)
            val fit=min((width-48f)/w.toFloat(),(height-48f)/h.toFloat()).coerceAtLeast(.001f); val sc=fit*scale
            val wx=(b[0]+b[2])/2.0 + (e.x-width/2f-panX)/sc
            val wy=(b[1]+b[3])/2.0 - (e.y-height/2f-panY)/sc
            val first=measureFirst
            if(first==null) { measureFirst=wx to wy; onMeasureResult?.invoke("Titik pertama dipilih") }
            else { val d=hypot(wx-first.first,wy-first.second); onMeasureResult?.invoke("Jarak: %.3f unit".format(d)); measureFirst=null }
            invalidate()
        }
        return true
    }
}

object DxfReader {
    fun parse(source:String):CadDoc {
        val a=source.replace("\r","").split("\n")
        val pairs=ArrayList<Pair<Int,String>>()
        var i=0
        while(i+1<a.size) { val code=a[i].trim().toIntOrNull(); if(code!=null) pairs.add(code to a[i+1].trim()); i+=2 }
        val lines=mutableListOf<CadLine>(); val circles=mutableListOf<CadCircle>(); val layers=mutableSetOf<String>(); val areas=mutableListOf<CadArea>(); val texts=mutableListOf<CadText>()
        var k=0
        while(k<pairs.size) {
            if(pairs[k].first==0) {
                val type=pairs[k].second.uppercase()
                var end=k+1; while(end<pairs.size && pairs[end].first!=0) end++
                val g=pairs.subList(k+1,end).groupBy({it.first},{it.second})
                fun num(code:Int)=g[code]?.firstOrNull()?.toDoubleOrNull() ?: 0.0
                val layer=g[8]?.firstOrNull()?.ifBlank { "0" } ?: "0"
                when(type) {
                    "LINE" -> { layers.add(layer); lines.add(CadLine(num(10),num(20),num(11),num(21),layer)) }
                    "CIRCLE" -> { layers.add(layer); circles.add(CadCircle(num(10),num(20),num(40).coerceAtLeast(0.0),layer)) }
                    "ARC" -> {
                        layers.add(layer)
                        val cx=num(10); val cy=num(20); val radius=num(40).coerceAtLeast(0.0)
                        val start=Math.toRadians(num(50)); var endAngle=Math.toRadians(num(51))
                        if (endAngle <= start) endAngle += 2.0 * Math.PI
                        val segments=max(8,ceil((endAngle-start)/(Math.PI/24.0)).toInt())
                        for (j in 0 until segments) {
                            val a1=start+(endAngle-start)*j/segments
                            val a2=start+(endAngle-start)*(j+1)/segments
                            lines.add(CadLine(cx+radius*cos(a1),cy+radius*sin(a1),cx+radius*cos(a2),cy+radius*sin(a2),layer))
                        }
                    }
                    "TEXT", "MTEXT" -> {
                        layers.add(layer)
                        val raw = if (type == "MTEXT") (g[3].orEmpty() + g[1].orEmpty()).joinToString("") else g[1]?.firstOrNull().orEmpty()
                        val value = raw.replace("\\P", "\n").replace("\\~", " ")
                            .replace(Regex("""\{[^{}]*}"""), "")
                        if (value.isNotBlank()) texts.add(CadText(num(10),num(20),value,num(40).coerceAtLeast(1.0),layer))
                    }
                    "LWPOLYLINE" -> {
                        layers.add(layer)
                        val xs=g[10].orEmpty().mapNotNull{it.toDoubleOrNull()}
                        val ys=g[20].orEmpty().mapNotNull{it.toDoubleOrNull()}
                        for(j in 0 until min(xs.size,ys.size)-1) lines.add(CadLine(xs[j],ys[j],xs[j+1],ys[j+1],layer))
                        if((g[70]?.firstOrNull()?.toIntOrNull() ?: 0) and 1 == 1 && xs.size>2 && ys.size>2) {
                            lines.add(CadLine(xs.last(),ys.last(),xs.first(),ys.first(),layer))
                            var twiceArea = 0.0
                            for (j in xs.indices) {
                                val next = (j + 1) % xs.size
                                twiceArea += xs[j] * ys[next] - xs[next] * ys[j]
                            }
                            areas.add(CadArea(layer, abs(twiceArea) / 2.0))
                        }
                    }
                }
                k=end
            } else k++
        }
        val coords=lines.flatMap{listOf(it.x1 to it.y1,it.x2 to it.y2)}+
            circles.flatMap{listOf((it.x-it.r) to it.y,(it.x+it.r) to it.y,it.x to (it.y-it.r),it.x to (it.y+it.r))}+
            texts.map { it.x to it.y }
        val minX=coords.minOfOrNull{it.first} ?: 0.0; val maxX=coords.maxOfOrNull{it.first} ?: 100.0
        val minY=coords.minOfOrNull{it.second} ?: 0.0; val maxY=coords.maxOfOrNull{it.second} ?: 100.0
        return CadDoc(lines,circles,doubleArrayOf(minX,minY,maxX,maxY),layers.ifEmpty { setOf("0") },areas,texts)
    }
}
