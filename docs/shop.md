# Shop

If you'd like to have something from Constitution for Human Creation in hand, you can find it in two outside shops. Buying is optional, and it's always free to read everything on this site.

<section class="appt" aria-labelledby="charter-edition-booklet">
<h2 id="charter-edition-booklet">Charter Edition booklet</h2>
<p><em>Constitution for Human Creation — Charter Edition</em> is a paperback booklet, $8.00.</p>
<p class="leads-to">Leads to Lulu Bookstore (lulu.com), an outside site.</p>
<p><a class="btn leave-link" data-site="Lulu" data-msg="You are about to visit the Lulu Bookstore (lulu.com), an outside site not run by Constitution for Human Creation. Orders, shipping, and returns are handled there." href="https://www.lulu.com/shop/rowe-heikkinen/constitution-for-human-creation/paperback/product-p6z5m58.html" target="_blank" rel="noopener">Get the booklet on Lulu</a></p>
</section>

<section class="appt" aria-labelledby="chc-shop">
<h2 id="chc-shop">CHC Shop</h2>
<p>The CHC Shop has tees, a mug, and a sticker.</p>
<p class="leads-to">Leads to Printful (chcag.printful.me), an outside site.</p>
<p><a class="btn leave-link" data-site="Printful" data-msg="You are about to visit the CHC Shop on Printful (chcag.printful.me), an outside site not run by Constitution for Human Creation. Orders, shipping, and returns are handled there." href="https://chcag.printful.me" target="_blank" rel="noopener">Visit the CHC Shop</a></p>
</section>

Orders, shipping, and returns are handled by Lulu and Printful.

<div class="leave-wrap" markdown="0">
<dialog id="leave-prompt" class="leave" aria-labelledby="leave-title" aria-describedby="leave-msg">
<h2 id="leave-title">You are leaving chcag.org</h2>
<p id="leave-msg"></p>
<p class="leave-actions"><a class="btn" id="leave-continue" href="#" target="_blank" rel="noopener">Continue</a> <button type="button" class="btn btn-secondary" id="leave-stay">Stay on chcag.org</button></p>
</dialog>
<script>
(function(){
var dlg=document.getElementById("leave-prompt");
if(!dlg||typeof dlg.showModal!=="function")return;
var msg=document.getElementById("leave-msg"),go=document.getElementById("leave-continue"),stay=document.getElementById("leave-stay"),opener=null;
document.querySelectorAll("a.leave-link").forEach(function(a){
a.addEventListener("click",function(e){
if(e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
e.preventDefault();opener=a;
msg.textContent=a.getAttribute("data-msg");
go.href=a.href;go.textContent="Continue to "+a.getAttribute("data-site");
dlg.showModal();stay.focus();
});});
stay.addEventListener("click",function(){dlg.close();});
go.addEventListener("click",function(){dlg.close();});
dlg.addEventListener("click",function(e){
if(e.target!==dlg)return;
var r=dlg.getBoundingClientRect();
if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dlg.close();
});
dlg.addEventListener("close",function(){if(opener)opener.focus();});
})();
</script>
</div>
