using System;
using System.IO;

public static class BclRoundTrip
{
    private static void WriteVarint(Stream stream, int value)
    {
        int shift = 0;
        while ((value >> shift) >= 128) shift += 7;
        while (shift > 0)
        {
            stream.WriteByte((byte)(((value >> shift) & 127) | 128));
            shift -= 7;
        }
        stream.WriteByte((byte)(value & 127));
    }

    public static byte[] Encode(byte[] bytes)
    {
        int size = bytes.Length;
        int[] histogram = new int[256];
        foreach (byte value in bytes) histogram[value]++;
        int leastCommon = 0;
        for (int i = 1; i < histogram.Length; i++)
            if (histogram[i] < histogram[leastCommon]) leastCommon = i;
        byte marker = (byte)leastCommon;

        int[] heads = new int[65536];
        int[] previous = new int[size];
        for (int i = 0; i < heads.Length; i++) heads[i] = -1;
        for (int i = 0; i < size - 1; i++)
        {
            int symbol = (bytes[i] << 8) | bytes[i + 1];
            previous[i] = heads[symbol];
            heads[symbol] = i;
        }
        previous[size - 1] = -1;

        using (var output = new MemoryStream())
        {
            output.WriteByte(marker);
            for (int pos = 0; pos < size;)
            {
                int remaining = size - pos;
                int bestLength = 3;
                int bestOffset = 0;
                if (remaining > 3)
                {
                    for (int match = previous[pos]; match >= 0; match = previous[match])
                    {
                        int distance = pos - match;
                        if (distance >= 100000 || bestLength >= remaining) break;
                        int limit = Math.Min(remaining, distance);
                        if (limit <= bestLength || bytes[pos + bestLength] != bytes[match + bestLength])
                            continue;
                        int length = 2;
                        while (length < limit && bytes[pos + length] == bytes[match + length]) length++;
                        if (length > bestLength)
                        {
                            bestLength = length;
                            bestOffset = distance;
                        }
                    }
                }
                bool useMatch = bestLength > 7
                    || (bestLength == 4 && bestOffset <= 0x7f)
                    || (bestLength == 5 && bestOffset <= 0x3fff)
                    || (bestLength == 6 && bestOffset <= 0x1fffff)
                    || (bestLength == 7 && bestOffset <= 0xfffffff);
                if (useMatch)
                {
                    output.WriteByte(marker);
                    WriteVarint(output, bestLength);
                    WriteVarint(output, bestOffset);
                    pos += bestLength;
                }
                else
                {
                    byte value = bytes[pos++];
                    output.WriteByte(value);
                    if (value == marker) output.WriteByte(0);
                }
            }
            return output.ToArray();
        }
    }
}
