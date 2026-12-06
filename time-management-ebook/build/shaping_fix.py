"""Workaround for an fpdf2 2.9.0 text-layer gap with complex scripts.

fpdf2's ``TTFFont.shape_text`` gives the unicode of a HarfBuzz cluster to only
the *first* glyph of that cluster.  Every further glyph that shares the cluster
gets an empty unicode tuple, and the PDF writer skips empty tuples when it
builds the font's ToUnicode CMap.  A text extractor that finds no CMap entry
falls back to the raw subset code, so copy/paste and in-PDF search come out
garbled (Devanagari "कि" extracts as "कि\x02", "दिन" as "दि\x02न").

The glyphs of a cluster are laid out in *visual* order while the cluster's
characters are in *logical* order, so the characters have to be spread across
the glyphs rather than dumped on the first one.  The characters are split into
consecutive chunks - one chunk per glyph, in glyph order - so that reading the
glyphs back in order always reproduces the logical string.  When a cluster
holds more glyphs than characters (a zero-width reph or similar), the surplus
glyphs are mapped to a zero-width space so that no code is left without a
ToUnicode entry.

Glyph shapes and positions are untouched - only the ToUnicode mapping changes.
"""

from bisect import bisect_left


def _install():
    """Monkeypatch fpdf2's TTFFont.shape_text with the corrected version."""
    from fpdf.fonts import TTFFont

    def shape_text(self, text, font_size_pt, text_shaping_params):
        if len(text) == 0:
            return []
        glyph_infos, glyph_positions = self.perform_harfbuzz_shaping(
            text, font_size_pt, text_shaping_params
        )

        def cluster_for_index(cluster_list, index):
            pos = bisect_left(cluster_list, index)
            if pos == 0:
                return cluster_list[0]
            if pos == len(cluster_list) or cluster_list[pos] != index:
                return cluster_list[pos - 1]
            return cluster_list[pos]

        cluster_list = sorted(int(gi.cluster) for gi in glyph_infos)
        cluster_mapping = {}
        for i in range(len(text)):
            cl = cluster_for_index(cluster_list, i)
            cluster_mapping.setdefault(cl, []).append(i)

        # group the glyphs of each cluster, keeping the visual order
        per_cluster = {}
        for pos, gi in enumerate(glyph_infos):
            per_cluster.setdefault(int(gi.cluster), []).append(pos)

        assigned = {}
        for cl, positions in per_cluster.items():
            idxs = cluster_mapping.get(cl, [])
            chars = [ord(text[i]) for i in idxs]
            n_g, n_c = len(positions), len(chars)
            if n_g <= n_c:
                base, rem = divmod(n_c, n_g)
                share = []
                start = 0
                for i in range(n_g):
                    size = base + (1 if i < rem else 0)
                    share.append(chars[start:start + size])
                    start += size
            else:
                # more glyphs than characters: one char each, then zero-width
                # spaces so that every code keeps a ToUnicode entry
                share = [[c] for c in chars]
                share += [[0x200B]] * (n_g - n_c)
            for pos, piece in zip(positions, share):
                assigned[pos] = tuple(piece)

        text_info = []
        for cluster_seq, gi in enumerate(glyph_infos):
            unicode = assigned.get(cluster_seq, ())
            gname = self.ttfont.getGlyphName(gi.codepoint)
            gwidth = round(self.scale * self.ttfont["hmtx"].metrics[gname][0])
            glyph = self.subset.get_glyph(
                glyph=gi.codepoint,
                unicode=unicode,
                glyph_name=gname,
                glyph_width=gwidth,
            )
            if glyph is None:
                continue
            force_positioning = False
            if (
                gwidth != glyph_positions[cluster_seq].x_advance
                or glyph_positions[cluster_seq].x_offset != 0
                or glyph_positions[cluster_seq].y_offset != 0
                or glyph_positions[cluster_seq].y_advance != 0
            ):
                force_positioning = True
            text_info.append(
                {
                    "mapped_char": self.subset.pick_glyph(glyph),
                    "x_advance": glyph_positions[cluster_seq].x_advance,
                    "y_advance": glyph_positions[cluster_seq].y_advance,
                    "x_offset": glyph_positions[cluster_seq].x_offset,
                    "y_offset": glyph_positions[cluster_seq].y_offset,
                    "force_positioning": force_positioning,
                }
            )
        return text_info

    TTFFont.shape_text = shape_text
