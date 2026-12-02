-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Dec 01, 2026 at 06:29 PM
-- Server version: 10.11.19-MariaDB
-- PHP Version: 8.5.13

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `divar_db`
--

-- --------------------------------------------------------

--
-- Table structure for table `admins`
--

CREATE TABLE `admins` (
  `adminID` int(11) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password` varchar(100) NOT NULL,
  `role` varchar(50) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_persian_ci;

--
-- Dumping data for table `admins`
--

INSERT INTO `admins` (`adminID`, `username`, `password`, `role`) VALUES
(1, 'admin', '03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4', 'مدیر ارشد نظارت'),
(2, 'support', '03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4', 'پشتیبان بررسی تخلفات');

-- --------------------------------------------------------

--
-- Table structure for table `ads`
--

CREATE TABLE `ads` (
  `adID` int(11) NOT NULL,
  `userID` int(11) NOT NULL,
  `categoryID` int(11) NOT NULL,
  `title` varchar(150) NOT NULL,
  `description` text DEFAULT NULL,
  `price` double NOT NULL,
  `STATUS` varchar(50) DEFAULT 'در انتظار تایید',
  `imageURLs` varchar(255) DEFAULT 'default.jpg',
  `isUpgraded` tinyint(1) DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_persian_ci;

--
-- Dumping data for table `ads`
--

INSERT INTO `ads` (`adID`, `userID`, `categoryID`, `title`, `description`, `price`, `STATUS`, `imageURLs`, `isUpgraded`) VALUES
(1, 1, 2, 'لپ‌تاپ ایسوس گیمینگ در حد نو', 'رم 16 گرافیک 4 بدون خط و خش', 45000000, 'تایید شده', 'default.jpg', 1),
(2, 2, 1, 'پژو ۲۰۶ تیپ ۲ مدل ۱۳۹۹', 'بی‌رنگ، بیمه تا آخر سال، فنی سالم', 480000000, 'در انتظار تایید', 'default.jpg', 0),
(3, 3, 3, 'آپارتمان ۸۵ متری در پونک', 'دو خواب، فول امکانات، طبقه سوم', 6500000000, 'تایید شده', 'default.jpg', 1),
(4, 1, 1, 'لپ‌تاپ ایسوس گیمینگ در حد نو', '', 45000000, 'در انتظار تایید', 'default.jpg', 0),
(5, 1, 1, 'لپ‌تاپ ایسوس گیمینگ در حد نو', '', 45000000, 'در انتظار تایید', 'default.jpg', 0),
(6, 1, 1, 'لپ‌تاپ ایسوس گیمینگ در حد نو', '', 45000000, 'رد شده', 'default.jpg', 0),
(7, 1, 2, 'پاوربانک ژاپني اصل اصل', 'اقا اصله اصله به هر چي قسم ', 5000000, 'رد شده', 'default.jpg', 0),
(9, 2, 2, 'پاوربانک ژاپني اصل اصل', '', 5000, 'در انتظار تایید', 'default.jpg', 0),
(10, 2, 1, 'ايفون 14', 'در حد نو', 240000000, 'در انتظار تایید', 'default.jpg', 0);

-- --------------------------------------------------------

--
-- Table structure for table `ad_moderation`
--

CREATE TABLE `ad_moderation` (
  `moderationID` int(11) NOT NULL,
  `adminID` int(11) NOT NULL,
  `adID` int(11) NOT NULL,
  `actionTaken` varchar(50) NOT NULL,
  `reason` varchar(255) DEFAULT NULL,
  `actionDate` datetime DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_persian_ci;

--
-- Dumping data for table `ad_moderation`
--

INSERT INTO `ad_moderation` (`moderationID`, `adminID`, `adID`, `actionTaken`, `reason`, `actionDate`) VALUES
(1, 1, 1, 'تایید آگهی', 'محتوا طبق قوانین است', '2026-11-29 12:59:14'),
(2, 2, 3, 'تایید آگهی', 'مدارک املاک بررسی شد', '2026-11-29 12:59:14'),
(3, 1, 6, 'رد شده', '', '2026-12-01 16:13:23'),
(4, 1, 6, 'رد شده', 'کسي که ميگه اصله معلومه فيکه', '2026-12-01 16:13:48'),
(6, 2, 7, 'رد شده', '', '2026-12-01 16:15:51');

-- --------------------------------------------------------

--
-- Table structure for table `categories`
--

CREATE TABLE `categories` (
  `categoryID` int(11) NOT NULL,
  `NAME` varchar(100) NOT NULL,
  `parentCategory` varchar(100) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_persian_ci;

--
-- Dumping data for table `categories`
--

INSERT INTO `categories` (`categoryID`, `NAME`, `parentCategory`) VALUES
(1, 'وسایل نقلیه', 'اصلی'),
(2, 'کالای دیجیتال', 'اصلی'),
(3, 'املاک', 'اصلی');

-- --------------------------------------------------------

--
-- Table structure for table `payments`
--

CREATE TABLE `payments` (
  `transactionID` varchar(50) NOT NULL,
  `adID` int(11) NOT NULL,
  `amount` double NOT NULL,
  `paymentDate` date NOT NULL,
  `paymentStatus` varchar(50) NOT NULL,
  `referenceCode` varchar(50) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_persian_ci;

--
-- Dumping data for table `payments`
--

INSERT INTO `payments` (`transactionID`, `adID`, `amount`, `paymentDate`, `paymentStatus`, `referenceCode`) VALUES
('TRX-1001', 1, 50000, '2025-02-18', 'Success', 'REF-987654'),
('TRX-1002', 3, 50000, '2025-02-19', 'Success', 'REF-123456');

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `userID` int(11) NOT NULL,
  `NAME` varchar(100) NOT NULL,
  `phoneNumber` varchar(15) NOT NULL,
  `registrationDate` date NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_persian_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`userID`, `NAME`, `phoneNumber`, `registrationDate`) VALUES
(1, 'ایلیا فلاح', '09121112233', '2025-01-10'),
(2, 'سارا محمدی', '09354445566', '2025-02-01'),
(3, 'رضا کاظمی', '09197778899', '2025-02-15');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `admins`
--
ALTER TABLE `admins`
  ADD PRIMARY KEY (`adminID`),
  ADD UNIQUE KEY `username` (`username`);

--
-- Indexes for table `ads`
--
ALTER TABLE `ads`
  ADD PRIMARY KEY (`adID`),
  ADD KEY `userID` (`userID`),
  ADD KEY `categoryID` (`categoryID`);

--
-- Indexes for table `ad_moderation`
--
ALTER TABLE `ad_moderation`
  ADD PRIMARY KEY (`moderationID`),
  ADD KEY `adminID` (`adminID`),
  ADD KEY `adID` (`adID`);

--
-- Indexes for table `categories`
--
ALTER TABLE `categories`
  ADD PRIMARY KEY (`categoryID`);

--
-- Indexes for table `payments`
--
ALTER TABLE `payments`
  ADD PRIMARY KEY (`transactionID`),
  ADD UNIQUE KEY `adID` (`adID`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`userID`),
  ADD UNIQUE KEY `phoneNumber` (`phoneNumber`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `admins`
--
ALTER TABLE `admins`
  MODIFY `adminID` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `ads`
--
ALTER TABLE `ads`
  MODIFY `adID` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT for table `ad_moderation`
--
ALTER TABLE `ad_moderation`
  MODIFY `moderationID` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- AUTO_INCREMENT for table `categories`
--
ALTER TABLE `categories`
  MODIFY `categoryID` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `userID` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `ads`
--
ALTER TABLE `ads`
  ADD CONSTRAINT `ads_ibfk_1` FOREIGN KEY (`userID`) REFERENCES `users` (`userID`) ON DELETE CASCADE,
  ADD CONSTRAINT `ads_ibfk_2` FOREIGN KEY (`categoryID`) REFERENCES `categories` (`categoryID`) ON DELETE CASCADE;

--
-- Constraints for table `ad_moderation`
--
ALTER TABLE `ad_moderation`
  ADD CONSTRAINT `ad_moderation_ibfk_1` FOREIGN KEY (`adminID`) REFERENCES `admins` (`adminID`) ON DELETE CASCADE,
  ADD CONSTRAINT `ad_moderation_ibfk_2` FOREIGN KEY (`adID`) REFERENCES `ads` (`adID`) ON DELETE CASCADE;

--
-- Constraints for table `payments`
--
ALTER TABLE `payments`
  ADD CONSTRAINT `payments_ibfk_1` FOREIGN KEY (`adID`) REFERENCES `ads` (`adID`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
