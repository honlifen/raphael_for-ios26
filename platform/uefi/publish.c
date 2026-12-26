#define VOL_BYTES 0x02000000ULL
STATIC BOOLEAN InKernelReservation(UINT64 Fd) {
  // Linux area [0x80000000,0x82a00000). The verified 112-byte shim precedes the FD.
  return Fd >= 0x80000070ULL && (Fd & 15)==0 &&
         Fd <= 0x82a00000ULL - 0x300000ULL - VOL_BYTES;
}
EFI_STATUS EFIAPI UniXNURamDiskDxeEntry(EFI_HANDLE ImageHandle, EFI_SYSTEM_TABLE *SystemTable) {
  EFI_STATUS Status;
  EFI_HANDLE Handle;
  EFI_HOB_GUID_TYPE *Hob = GetFirstGuidHob(&mTransportGuid);
  BOOLEAN Valid = FALSE;
  UINT32 Crc;
  if (Hob && GET_GUID_HOB_DATA_SIZE(Hob)==8) {
    UINT64 Fd = ReadUnaligned64(GET_GUID_HOB_DATA(Hob));
    if (InKernelReservation(Fd)) {
      mRamBase = (UINT8 *)(UINTN)(Fd+0x300000);
      Valid = !EFI_ERROR(gBS->CalculateCrc32(mRamBase,512,&Crc)) && Crc==HEADER_CRC &&
              !EFI_ERROR(gBS->CalculateCrc32(mRamBase,VOL_BYTES,&Crc)) && Crc==FULL_CRC;
    }
  }
  mSourceBytes = Valid ? VOL_BYTES : 1474560;
  mLogicalBytes = mSourceBytes;
  if (!Valid) {
    mRamBase=AllocateZeroPool(mSourceBytes);
    if (!mRamBase) return EFI_OUT_OF_RESOURCES;
    /*fallback*/
  }
