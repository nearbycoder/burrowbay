mergeInto(LibraryManager.library, {
  // In.TakeMouse: the page asks the browser for the mouse, or lets it go
  BurrowbayMouse: function (on) { if (window.grabMouse) window.grabMouse(!!on); }
});
