<?php
$host = 'localhost';
// $port = '3307'; // مريم: احذفوا هذا السطر اذا بتشغلونه, حطيته لانه يشتغل عندي بهذا المنفذ
$db   = 'khebrah';
$user = 'root';
$pass = '';
$charset = 'utf8mb4';

$options = [
    PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION, 
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,       
    PDO::ATTR_EMULATE_PREPARES   => false,                  
];


$dsn = "mysql:host=$host;dbname=$db;charset=$charset"; //port=$port;

try {
     $pdo = new PDO($dsn, $user, $pass, $options);
     // يمكنك تفعيل السطر التالي للتأكد من الاتصال ثم حذفه لاحقاً
     // echo ;//"تم الاتصال بنجاح!"
} catch (\PDOException $e) {
     die("فشل الاتصال بقاعدة البيانات: " . $e->getMessage());
}
?>