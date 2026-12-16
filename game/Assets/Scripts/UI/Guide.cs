using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    public partial class Ui
    {
        const string SellDirections = "From Lot 9, go up the boardwalk stairs and turn left at the top. Face Marge at Shell & Sell, press [USE] and choose Sell everything.";
        const string WalkHelp = "Move [MOVE] and look [LOOK]. Walk down the steps and through the gap in the rope, onto the sand.";
        const string DigHelp = "Aim down at the marker. Hold [FIRE] until the ore lands in your pack.";
        const string ClimbHelp = "Face a wall and hold [JUMP] to climb it. Keep holding and you'll pull yourself out over the top.";
        static string ShortcutsText => In.Say(In.Device == Device.Touch ? "Book on the left     [PAUSE] Pause" : "[SHOP] Field Book     [PAUSE] Pause");
        static string CheckPack => In.Device == Device.Touch ? "Tap the book to check your pack." : "Check your pack with [SHOP].";

        void GuideScreen()
        {
            var p = Panel(null, "Your first sale", ShortcutsText, "settings");
            var b = Body(p);
            Tile(b, "lot9", "1. Find Lot 9", In.Say(WalkHelp), "full small");
            Tile(b, "ore_sea_glass", "2. Dig for ore", In.Say("Aim at the sand and hold [FIRE]. Sweep sideways to stay shallow. " + CheckPack), "full small");
            Tile(b, "gear_pack", "3. Climb out", In.Say(ClimbHelp), "full small");
            Tile(b, "bounty_sell", "4. Sell your ore", In.Say(SellDirections), "full small");
            b.B(S.tutorial ? "Skip tutorial" : "Show tutorial", () => { S.tutorial = !S.tutorial; Close(); }, "big first");
        }

        VisualElement lesson, lessonIcon, marker, markerTip;
        Label lessonTitle, lessonText, lessonKeys, markerText;
        Device lessonDevice;
        string lastLesson, markerName;
        int markerDistance, markerDirection;
        float markerSeen = 1;

        void BuildGuide()
        {
            lesson = hud.E("lesson hide");
            var header = lesson.E("row");
            lessonIcon = header.Ic("lot9");
            lessonTitle = header.L("", "h");
            lessonText = lesson.L("", "instructions wrap");
            lessonKeys = lesson.L("", "shortcuts");
            marker = hud.E("waypoint hide");
            markerTip = marker.E("point");
            markerText = marker.L("", "h");
        }

        void Lesson(string title, string icon, string text)
        {
            if (lastLesson == title && lessonDevice == In.Device) return;
            lastLesson = title;
            lessonDevice = In.Device;
            lessonIcon.SetIcon(icon);
            lessonTitle.Set(title);
            lessonText.Set(In.Say(text));
            lessonKeys.Set(ShortcutsText);
        }

        // Derive the current task from the world, so loading halfway through, finding different ore,
        // or losing the pack doesn't leave a player waiting for an event that already happened.
        void Guide()
        {
            var p = G.P.transform.position;
            bool guiding = S.tutorial && !G.Busy;
            lesson.Show(guiding);
            tipbox.Show(!guiding);
            if (G.Busy) { marker.Show(false); return; }

            if (S.pack.Count > 0)
            {
                if (G.P.Depth > .45f)
                {
                    if (guiding) Lesson("3 / 4   Climb out", "gear_pack", ClimbHelp);
                    // nothing more fits: point at the lift
                    if (G.PackFree <= 0 && Lift.WayUp(G.P.Depth, out var lift)) Mark(lift, "Lift up", true);
                    else marker.Show(false);
                }
                else if (guiding && p.z < 23)
                {
                    Lesson("3 / 4   Back to town", "gear_pack", In.Device == Device.Touch
                        ? "Tap the book to check your pack. Go up the stairs and turn left for Marge."
                        : "Check your pack with [SHOP]. Go up the stairs and turn left for Marge.");
                    Mark(new Vector3(0, Town.Deck + .3f, 24), "Boardwalk");
                }
                else
                {
                    if (guiding) Lesson("4 / 4   Sell your ore", "bounty_sell", "Face Marge at Shell & Sell. Press [USE] and choose Sell everything.");
                    if (guiding) Mark(Town.Folk["marge"].transform.position + Vector3.up * 2.25f, "Sell to Marge");
                    else marker.Show(false);   // her own sign says it (see Signs)
                }
                return;
            }

            if (!guiding) { marker.Show(false); return; }
            var glass = G.F.FirstGlass;
            if (S.Taken(glass.id) || G.P.Depth > 1)
            {
                if (p.z > 16)
                {
                    Lesson("1 / 4   Find Lot 9", "lot9", WalkHelp);
                    Mark(new Vector3(0, 0, 12), "Lot 9");
                }
                else
                {
                    marker.Show(false);
                    Lesson("2 / 4   Find ore", "ore_sea_glass", "Hold [FIRE] to dig. Underground, a ring marks each piece of ore: dig toward one.");
                }
                return;
            }
            var target = (Vector3)glass.p + Vector3.up * .42f;
            bool close = Vector3.Distance(p, target) < 2;
            if (close) Lesson("2 / 4   Dig up sea glass", "ore_sea_glass", DigHelp);
            else if (p.z < 16) Lesson("2 / 4   Find sea glass", "ore_sea_glass", "Move [MOVE] to the marker, then look down at the sand.");
            else Lesson("1 / 4   Find Lot 9", "lot9", WalkHelp);
            Mark(target, close ? "Dig here" : "Lot 9");
        }

        // Project the actual destination. Behind the camera the projection reverses left and right,
        // so use the player's bearing instead. Keep the crosshair and the dialogue area clear.
        void Mark(Vector3 target, string name, bool always = false)
        {
            Vector3 v = G.Cam.WorldToViewportPoint(target);
            bool behind = v.z <= 0;
            bool outside = behind || v.x < 0 || v.x > 1 || v.y < 0 || v.y > 1;
            // once you can use what it points at, the prompt under the crosshair says so
            bool there = Prompting && Interact.Current != null && (Interact.Current.At() - target).sqrMagnitude < 16;
            if (there || !S.tutorial && !always && outside) { marker.Show(false); return; }
            marker.Show(true);
            var size = hud.layout.size;
            int dir = 0;
            float x = v.x * size.x, y = (1 - v.y) * size.y;
            if (behind || v.x < 0 || v.x > 1)
            {
                dir = Vector3.Dot(G.P.transform.right, target - G.P.transform.position) < 0 ? -1 : 1;
                x = dir < 0 ? 0 : size.x;
                y = size.y * .52f;
            }
            else if (v.y < 0 || v.y > 1) dir = v.y < 0 ? -2 : 2;

            float left = Mathf.Clamp(x, 155, size.x - 155), wide = marker.layout.width, high = marker.layout.height;
            if (!(wide > 1)) { wide = 240; high = 46; }   // not laid out yet
            // under whatever title or card is up, over the prompt, and gone while it would cover what you just picked up
            float roof = 215, above = hud.worldBound.y;
            if (cardOn) roof = Mathf.Max(360, cardBox.worldBound.yMax - above + high + 14);
            else if (banner.resolvedStyle.opacity > .02f) roof = Mathf.Max(roof, banB.worldBound.yMax - above + high + 14);
            float top = Mathf.Clamp(y - 24, roof, Mathf.Max(roof, size.y * .64f));
            if (Prompting)
            {
                var box = promptT.worldBound;
                box.position -= hud.worldBound.position;
                if (Mathf.Abs(left - box.center.x) < (wide + box.width) * .5f + 10 && top > box.yMin - 16 && top - high < box.yMax + 8) top = box.yMin - 16;
            }
            float off = y - 24 - top;
            marker.style.left = left;
            marker.style.top = top;
            bool hides = Hits(lines, new Rect(left - wide * .5f - size.x * .5f, top - high - size.y * .5f, wide, high + 10));
            markerSeen = hides ? 0 : Mathf.MoveTowards(markerSeen, 1, Time.unscaledDeltaTime * 8);
            marker.style.opacity = markerSeen;
            // pushed well off its spot by the talk box or the panels: its arrow would point at the wrong place, so say where to look
            // (a find's card is gone in a moment: no arrow will do till then)
            if (dir == 0 && off > 30) dir = -2;
            else if (dir == 0 && off < -30) dir = cardOn ? 3 : 2;
            int metres = Mathf.RoundToInt(Vector3.Distance(G.P.transform.position, target));
            if (markerName == name && metres == markerDistance && dir == markerDirection) return;
            markerName = name;
            markerDistance = metres;
            markerDirection = dir;
            markerTip.Show(dir == 0);
            string label = metres > 2 ? $"{name}  ·  {metres} m" : name;
            markerText.Set(dir switch
            {
                -1 => "‹  " + label, 1 => label + "  ›",
                -2 => name + "  ·  Look down", 2 => name + "  ·  Look up",
                _ => label
            });
        }
    }
}
